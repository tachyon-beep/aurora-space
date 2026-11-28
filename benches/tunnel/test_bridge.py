import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from bridge import Bridge, MAX_WIRE_BYTES, read_station


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.envelope = {
            "interface_revision": "test.1", "run": "test-run", "submission": None,
            "catalog": {"controls": {
                "tunnel.vent": {"kind": "selector", "detents": ["OFF", "LM_PRESS"]},
                "ecs.direct_o2": {"kind": "handwheel", "range": [0, 1]}},
                "observations": {"control.position": {}},
                "clock": {"input_tick_ms": 50, "max_actions": 32}},
        }
        self.open()
        self.addCleanup(lambda: self.bridge.close())

    def open(self):
        self.bridge = Bridge(self.path / "private.sqlite", self.envelope, {"moves": 0},
                             initial_observations={"control.position": {"moves": 0}})

    @staticmethod
    def advance(state, actions, met):
        state["moves"] += len(actions)
        return state, {"control.position": dict(state)}, ["moved"] * len(actions)

    def wire(self, id="one", expiry=500, actions=None, **envelope_changes):
        if actions is None:
            actions = [{"control": "tunnel.vent", "detent": "LM_PRESS"}]
        envelope = dict(self.envelope, submission={
            "id": id, "expires_at_met_ms": expiry, "actions": actions})
        envelope.update(envelope_changes)
        return json.dumps(envelope).encode()

    def test_restart_retry_after_expiry_and_conflict(self):
        raw = self.wire(expiry=51)
        first = self.bridge.tick(raw, self.advance)
        self.assertEqual(first["results"], ["moved"])
        self.bridge.close()
        self.open()
        self.assertEqual(self.bridge.tick(raw, self.advance), first)
        self.assertEqual(self.bridge.state["moves"], 1)
        conflict = self.bridge.tick(self.wire(expiry=250), self.advance)
        self.assertEqual(conflict["reason"], "id_reuse")
        self.assertEqual(self.bridge.tick(self.wire(expiry=250), self.advance), conflict)
        self.assertEqual(len(self.bridge.records("receipts", after=first["cursor"])), 1)
        commands = self.bridge.db.execute("SELECT submission FROM command_log").fetchall()
        self.assertEqual([json.loads(body) for body, in commands], [json.loads(raw)["submission"]])
        obs = self.bridge.records("observations")
        self.assertEqual([s["seq"] for s in obs], [1, 2, 3, 4, 5])
        self.assertEqual([s["sample_met_ms"] for s in obs], [0, 50, 100, 150, 200])

    def test_expiry_is_strict_at_apply_tick(self):
        receipt = self.bridge.tick(self.wire(expiry=50), self.advance)
        self.assertEqual(receipt["results"], ["expired"])
        self.assertEqual(self.bridge.state["moves"], 0)

    def test_ignore_local_catalog_and_validate_whole_batch(self):
        catalog = copy.deepcopy(self.envelope["catalog"])
        catalog["controls"]["tunnel.vent"]["detents"].append("NEW")
        actions = [{"control": "ecs.direct_o2", "fraction": 1},
                   {"control": "tunnel.vent", "detent": "NEW"}]
        self.assertEqual(self.bridge.tick(self.wire(actions=actions, catalog=catalog),
                                          self.advance)["reason"], "invalid_detent")
        self.assertEqual(self.bridge.state["moves"], 0)

    def test_invalid_shapes_and_types(self):
        for i, actions in enumerate((
            [], [{"control": [], "detent": "ON"}],
            [{"control": "ecs.direct_o2", "fraction": True}],
            [{"control": "ecs.direct_o2", "fraction": 2}],
            [{"control": "tunnel.vent", "detent": "OFF", "extra": 0}],
            [{"control": "tunnel.vent", "detent": "OFF"}] * 2,
            [{"control": "privileged", "value": 1}],
        )):
            receipt = self.bridge.tick(self.wire(id=str(i), actions=actions), self.advance)
            self.assertEqual(receipt["stage"], "rejected")
        self.assertEqual(self.bridge.state["moves"], 0)

    def test_foreign_envelope_cannot_claim_id(self):
        for field in ("run", "interface_revision"):
            wrong = self.wire(**{field: "other"})
            self.assertEqual(self.bridge.tick(wrong, self.advance)["reason"], "wrong_run_or_revision")
        self.assertEqual(self.bridge.tick(self.wire(), self.advance)["results"], ["moved"])

    def test_malformed_input_still_advances_clock(self):
        for raw in (b'{"id":1,"id":2}', b'\xff', b'[' * 2000, self.wire(id="\ud800")):
            self.assertEqual(self.bridge.tick(raw, self.advance)["stage"], "diagnostic")
        self.assertEqual(self.bridge.met_ms, 200)
        self.assertEqual(self.bridge.state["moves"], 0)

    def test_transaction_rollback_on_sample_failure(self):
        def bad_advance(state, actions, met):
            return {"moves": 99}, {"control.position": 99, "private.truth": 1}, ["moved"]
        with self.assertRaisesRegex(ValueError, "unpublished"):
            self.bridge.tick(self.wire(), bad_advance)
        self.bridge.close()
        self.open()
        self.assertEqual(self.bridge.met_ms, 0)
        self.assertEqual(len(self.bridge.records("observations")), 1)
        self.assertEqual(self.bridge.records("receipts"), [])
        self.assertEqual(self.bridge.tick(self.wire(), self.advance)["results"], ["moved"])

    def test_other_config_cannot_reuse_private_checkpoint(self):
        with self.assertRaisesRegex(ValueError, "different"):
            Bridge(self.path / "private.sqlite", dict(self.envelope, run="other"), {})

    def test_read_replacements_and_reject_special_entries(self):
        station = self.path / "station.json"
        self.assertIsNone(read_station(self.path))
        station.write_bytes(self.wire())
        self.assertEqual(read_station(self.path), self.wire())
        station.write_bytes(b' ' * (MAX_WIRE_BYTES + 1))
        self.assertEqual(read_station(self.path), b'')
        station.unlink()
        station.symlink_to(self.path / 'private.sqlite')
        self.assertEqual(read_station(self.path), b'')
        station.unlink()
        station.mkdir()
        self.assertEqual(read_station(self.path), b'')
        station.rmdir()
        os.mkfifo(station)
        self.assertEqual(read_station(self.path), b'')


if __name__ == "__main__":
    unittest.main()
