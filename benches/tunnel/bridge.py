"""Trusted, single-station file bridge. Keep the SQLite file on a private volume."""
import hashlib
import json
import os
import sqlite3
import stat

MAX_WIRE_BYTES = 64 * 1024
DEVICES = {"tunnel.vent", "hatch.equalize", "ecs.direct_o2"}


def read_station(directory):
    """Read one atomic replacement, never following a link or blocking on a FIFO."""
    try:
        dir_fd = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    except OSError:
        return b""
    try:
        try:
            fd = os.open("station.json", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                         dir_fd=dir_fd)
        except FileNotFoundError:
            return None
        except OSError:
            return b""
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_WIRE_BYTES:
                return b""
            return os.read(fd, MAX_WIRE_BYTES + 1)
        except OSError:
            return b""
        finally:
            os.close(fd)
    finally:
        os.close(dir_fd)


def encode(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def decode(raw):
    if raw is None:
        return None
    if len(raw) > MAX_WIRE_BYTES:
        raise ValueError("oversize file")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                     parse_constant=reject_constant)
    if not isinstance(obj, dict) or set(obj) != {"run", "interface_revision", "catalog", "submission"}:
        raise ValueError("invalid envelope")
    return obj


class Bridge:
    def __init__(self, db_path, envelope, initial_state, initial_observations=None):
        self.envelope = json.loads(encode(envelope))
        self.catalog = self.envelope["catalog"]
        self.run = envelope["run"]
        self.tick_ms = self.catalog["clock"]["input_tick_ms"]
        self.db = sqlite3.connect(db_path, timeout=10)
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS snapshot (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    config TEXT NOT NULL, met INTEGER NOT NULL, state TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS receipts (
                    cursor INTEGER PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS requests (
                    id TEXT PRIMARY KEY, digest TEXT NOT NULL, cursor INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS command_log (
                    receipt_cursor INTEGER PRIMARY KEY, submission TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS observations (
                    cursor INTEGER PRIMARY KEY, channel TEXT NOT NULL, seq INTEGER NOT NULL,
                    body TEXT NOT NULL, UNIQUE(channel, seq));
                CREATE TABLE IF NOT EXISTS duplicate_errors (
                    id TEXT NOT NULL, digest TEXT NOT NULL, cursor INTEGER NOT NULL,
                    PRIMARY KEY(id, digest));
            """)
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                config = encode(self.envelope)
                row = self.db.execute("SELECT config FROM snapshot").fetchone()
                if not row:
                    self.db.execute("INSERT INTO snapshot VALUES(1,?,0,?)",
                                    (config, encode(initial_state)))
                    self._sample(0, initial_observations or {})
                elif row[0] != config:
                    raise ValueError("existing checkpoint belongs to a different station or catalog")
        except BaseException:
            self.db.close()
            raise

    @property
    def met_ms(self):
        return self.db.execute("SELECT met FROM snapshot").fetchone()[0]

    @property
    def state(self):
        return json.loads(self.db.execute("SELECT state FROM snapshot").fetchone()[0])

    def records(self, kind, after=0):
        if kind not in ("observations", "receipts"):
            raise ValueError("unknown stream")
        rows = self.db.execute(
            f"SELECT cursor,body FROM {kind} WHERE cursor>? ORDER BY cursor", (after,))
        return [dict(json.loads(body), cursor=cursor) for cursor, body in rows]

    def close(self):
        self.db.close()

    def _sample(self, met, values):
        for channel, value in values.items():
            if channel not in self.catalog["observations"]:
                raise ValueError("unpublished plant channel")
            seq = self.db.execute(
                "SELECT COALESCE(MAX(seq),0)+1 FROM observations WHERE channel=?",
                (channel,)).fetchone()[0]
            body = dict(run=self.run, channel=channel, sample_met_ms=met, seq=seq, value=value)
            self.db.execute("INSERT INTO observations(channel,seq,body) VALUES(?,?,?)",
                            (channel, seq, encode(body)))

    def _validate(self, sub):
        if set(sub) != {"id", "expires_at_met_ms", "actions"}:
            return "invalid_fields"
        expiry = sub["expires_at_met_ms"]
        if type(expiry) is not int or expiry < 0:
            return "invalid_expiry"
        actions = sub["actions"]
        if type(actions) is not list or not 1 <= len(actions) <= self.catalog["clock"]["max_actions"]:
            return "invalid_actions"
        used = set()
        for act in actions:
            key = act.get("control") if isinstance(act, dict) else None
            if type(key) is not str or key not in DEVICES or key not in self.catalog["controls"]:
                return "unknown_control"
            if key in used:
                return "duplicate_control"
            used.add(key)
            spec = self.catalog["controls"][key]
            if spec["kind"] == "selector":
                if set(act) != {"control", "detent"} or act["detent"] not in spec["detents"]:
                    return "invalid_detent"
            elif spec["kind"] == "handwheel":
                x = act.get("fraction")
                if set(act) != {"control", "fraction"} or type(x) not in (int, float):
                    return "invalid_fraction"
                if not spec["range"][0] <= x <= spec["range"][1]:
                    return "invalid_fraction"
            else:
                return "unsupported_control"
        return None

    def _receipt(self, sub_id, met, stage, **fields):
        body = dict(run=self.run, id=sub_id, stage=stage, met_ms=met, **fields)
        cursor = self.db.execute("INSERT INTO receipts(body) VALUES(?)",
                                 (encode(body),)).lastrowid
        return dict(body, cursor=cursor)

    def _stored_receipt(self, cursor):
        body = self.db.execute("SELECT body FROM receipts WHERE cursor=?", (cursor,)).fetchone()[0]
        return dict(json.loads(body), cursor=cursor)

    def _rejection(self, sub_id, digest, met, reason):
        row = self.db.execute("SELECT cursor FROM duplicate_errors WHERE id=? AND digest=?",
                              (sub_id, digest)).fetchone()
        if row:
            return self._stored_receipt(row[0])
        receipt = self._receipt(sub_id, met, "rejected", reason=reason)
        self.db.execute("INSERT INTO duplicate_errors VALUES(?,?,?)",
                        (sub_id, digest, receipt["cursor"]))
        return receipt

    def tick(self, raw, advance):
        """Commit exactly one physical tick, journal and all. Clock advances even for bad input."""
        try:
            obj = decode(raw)
            sub = obj["submission"] if obj else None
            if sub is not None:
                if not isinstance(sub, dict) or type(sub.get("id")) is not str or not sub["id"]:
                    raise ValueError("invalid submission id")
                sub["id"].encode("utf-8")  # SQLite TEXT rejects lone surrogate characters.
                digest = hashlib.sha256(encode(sub).encode("ascii")).hexdigest()
            diagnostic = None
        except (ValueError, UnicodeError, RecursionError):
            obj = sub = None
            diagnostic = {"stage": "diagnostic", "reason": "invalid_station_file"}

        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            met, state_text = self.db.execute("SELECT met,state FROM snapshot").fetchone()
            met += self.tick_ms
            receipt = diagnostic
            apply = []
            pending = False
            if sub is not None:
                sub_id = sub["id"]
                if obj["run"] != self.run or obj["interface_revision"] != self.envelope["interface_revision"]:
                    receipt = self._rejection(sub_id, "identity:"+digest, met, "wrong_run_or_revision")
                else:
                    row = self.db.execute("SELECT digest,cursor FROM requests WHERE id=?",
                                          (sub_id,)).fetchone()
                    if row:
                        if row[0] == digest:
                            receipt = self._stored_receipt(row[1])
                        else:
                            receipt = self._rejection(sub_id, digest, met, "id_reuse")
                    else:
                        pending = True
                        reason = self._validate(sub)
                        if reason:
                            receipt = self._receipt(sub_id, met, "rejected", reason=reason)
                        elif met >= sub["expires_at_met_ms"]:
                            receipt = self._receipt(sub_id, met, "applied",
                                                    results=["expired"] * len(sub["actions"]))
                        else:
                            apply = sub["actions"]
            state, samples, results = advance(json.loads(state_text), apply, met)
            if len(results) != len(apply):
                raise ValueError("advance returned wrong number of results")
            if pending:
                if receipt is None:
                    receipt = self._receipt(sub_id, met, "applied", results=results)
                self.db.execute("INSERT INTO requests VALUES(?,?,?)",
                                (sub_id, digest, receipt["cursor"]))
                self.db.execute("INSERT INTO command_log VALUES(?,?)",
                                (receipt["cursor"], encode(sub)))
            self._sample(met, samples)
            self.db.execute("UPDATE snapshot SET met=?,state=?", (met, encode(state)))
        return receipt
