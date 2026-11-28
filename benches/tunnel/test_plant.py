import json
import math
import unittest

if __package__:
    from . import plant
else:
    import plant


def inventory(state):
    return sum(state[k] for k in ("cm", "tunnel", "lm", "reserve", "exhaust"))


class PlantTests(unittest.TestCase):
    def setUp(self):
        self.positions = plant.DEFAULT_POSITIONS.copy()

    def test_mixed_cabins_converge_to_volume_weighted_equilibrium(self):
        state = plant.initial_state("sealed")
        state["lm_dump_open"] = True
        self.positions["hatch.equalize"] = "OPEN"
        end = plant.step(state, self.positions, 2_000_000)
        volumes = {"cm": plant.CM_L, "tunnel": plant.TUNNEL_L, "lm": plant.LM_L}
        equilibrium = sum(state[k] for k in volumes) / sum(volumes.values())
        for k, size in volumes.items():
            self.assertAlmostEqual(end[k] / size, equilibrium, delta=0.004)
        self.assertAlmostEqual(inventory(end), inventory(state), places=7)

    def test_equalizer_and_manifold_move_gas_with_reversed_pressure(self):
        for control, position in [("hatch.equalize", "OPEN"), ("tunnel.vent", "LM_PRESS")]:
            with self.subTest(control=control):
                state = plant.initial_state("sealed")
                state["tunnel"] = plant.TUNNEL_L * 5.8
                end = plant.step(state, {**self.positions, control: position}, 1000)
                self.assertGreater(end["cm"], state["cm"])
                self.assertLess(end["tunnel"], state["tunnel"])
                self.assertAlmostEqual(inventory(end), inventory(state))

    def test_lm_relief_only_flows_above_cracking_pressure(self):
        for delta in (5.39, 5.40, 5.41):
            with self.subTest(delta=delta):
                state = plant.initial_state("sealed")
                state["tunnel"] = plant.TUNNEL_L
                state["lm"] = (1.0 + delta) * plant.LM_L
                end = plant.step(state, self.positions, 60_000)
                self.assertAlmostEqual(inventory(end), inventory(state))
                if delta <= 5.4:
                    self.assertAlmostEqual(end["lm"], state["lm"])
                else:
                    self.assertLess(end["lm"], state["lm"])
                    self.assertGreaterEqual(end["lm"] / plant.LM_L -
                                            end["tunnel"] / plant.TUNNEL_L, 5.4)

    def test_seal_and_leak_hold_match_independent_mass_loss(self):
        for scenario, expected_loss in [("sealed", 0.00), ("leaking", 0.20)]:
            with self.subTest(scenario=scenario):
                state = plant.initial_state(scenario)
                state["tunnel"] = 2.5 * plant.TUNNEL_L
                end = plant.step(state, self.positions, 60000)
                loss = (state["tunnel"] - end["tunnel"]) / plant.TUNNEL_L
                self.assertAlmostEqual(loss, expected_loss, places=9)
                self.assertAlmostEqual(end["exhaust"], expected_loss * plant.TUNNEL_L, places=8)

    def test_trapped_or_frozen_face_can_hide_real_flow(self):
        for manifold in ("OFF", "LM_TUNNEL_VENT"):
            state = plant.initial_state("leaking")
            positions = {**self.positions, "tunnel.vent": manifold}
            end = plant.step(state, positions, 15000)
            self.assertEqual(state["diff_face"], end["diff_face"])
            self.assertLess(end["tunnel"], state["tunnel"])
        positions = {**self.positions, "tunnel.vent": "LM_PRESS"}
        for scenario, expected_face in [("sealed", 0.0), ("frozen", 3.0)]:
            state = plant.initial_state(scenario)
            end = plant.step(state, positions, 2000)
            self.assertEqual(plant.observe(end, positions)["tunnel.delta_p"], expected_face)
            self.assertGreater(end["tunnel"], state["tunnel"])

    def test_mass_accounting_and_supply_exhaustion(self):
        state = plant.initial_state("leaking")
        state["reserve"] = 0.01
        positions = {**self.positions, "ecs.direct_o2": 1, "hatch.equalize": "OPEN",
                     "tunnel.vent": "LM_TUNNEL_VENT"}
        end = plant.step(state, positions, 5000)
        self.assertEqual(end["reserve"], 0)
        self.assertGreater(end["exhaust"], 0)
        self.assertEqual(plant.observe(end, positions)["ecs.o2_flow"], 0)
        self.assertAlmostEqual(inventory(end), inventory(state), places=8)

    def test_refinement_and_checkpoint_replay(self):
        positions = {**self.positions, "ecs.direct_o2": 0.4, "hatch.equalize": "OPEN"}
        state = plant.initial_state("leaking")
        state["lm_dump_open"] = True
        full = plant.step(state, positions, 60000)
        half = plant.step(state, positions, 30000)
        replay = plant.step(json.loads(json.dumps(half)), positions, 30000)
        self.assertEqual(full, replay)
        fine = state
        for _ in range(2400):
            fine = plant.step(fine, positions, 25)
        self.assertLess(abs(full["tunnel"] - fine["tunnel"]) / plant.TUNNEL_L, 0.001)
        self.assertEqual(state["elapsed_ms"], 0)
        self.assertTrue(all(math.isfinite(full[k]) and full[k] >= 0
                            for k in ("cm", "lm", "tunnel", "reserve", "exhaust")))

    def test_observation_allowlist_and_private_state_purity(self):
        state = plant.initial_state("leaking")
        public = plant.observe(state, self.positions)
        self.assertEqual(set(public), {"control.position", "cabin.pressure",
                                       "tunnel.delta_p", "ecs.o2_flow"})
        public["control.position"]["tunnel.vent"] = "OFF"
        self.assertEqual(self.positions["tunnel.vent"], "LM_CM_DELTA_P")
        self.assertEqual(state, plant.initial_state("leaking"))


if __name__ == "__main__":
    unittest.main()
