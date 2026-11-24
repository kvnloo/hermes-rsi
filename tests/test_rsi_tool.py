"""Unit tests for the rsi_status tool. Stdlib only: `python3 -m unittest discover -s tests -v`."""
import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rsi_tool", ROOT / "rsi_tool.py")
assert spec is not None and spec.loader is not None
rsi_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rsi_tool)

CARD = {
    "version": "v1", "arm": "jepa-mse", "encoder": "all-MiniLM-L6-v2", "turns": 100, "corrections": 30,
    "harness": {
        "test": 20, "correction_rate_test": 0.333333333,
        "T1_retrieval": {"random": [0.12, 0.19], "jepa-mse": [0.2288, 0.29, 0.0017]},
        "T2_mode": {"majority": [0.18, 0.49], "jepa-mse": [0.32, 0.6]},
        "T3_gate": {"base emb": [0.554, 0.146, [0.1, 0.17]]},
    },
}


def make_work(tmp: Path, decisions=()):
    (tmp / "models" / "v1").mkdir(parents=True)
    (tmp / "current.json").write_text(json.dumps({"version": "v1"}))
    (tmp / "models" / "v1" / "card.json").write_text(json.dumps(CARD))
    conn = sqlite3.connect(tmp / "data.db")
    conn.execute("""CREATE TABLE decisions (session_id TEXT, ts REAL, arm TEXT, fired INTEGER, version TEXT,
        p REAL, mode INTEGER, quotes TEXT, guidance TEXT, n_changed INTEGER, platform TEXT, model TEXT,
        reply_tail TEXT, evidence TEXT, evidence_present INTEGER)""")
    for sid, ts, arm, fired, have in decisions:
        conn.execute("INSERT INTO decisions (session_id, ts, arm, fired, evidence_present) VALUES (?,?,?,?,?)",
                     (sid, ts, arm, fired, have))
    conn.commit()
    conn.close()
    return tmp


class RsiStatusTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_model_card_is_summarised(self):
        m = rsi_tool.model_summary(make_work(self.tmp))
        self.assertEqual(m["version"], "v1")
        self.assertEqual(m["arm"], "jepa-mse")
        self.assertEqual(m["T1_retrieval"], {"random": 0.12, "jepa-mse": 0.2288})
        self.assertEqual(m["T2_mode"]["jepa-mse"], 0.32)
        self.assertEqual(m["T3_gate"], {"base emb": 0.554})
        self.assertEqual(m["correction_rate_test"], 0.3333)

    def test_decisions_grouped_by_arm(self):
        work = make_work(self.tmp, [("a", 100, "treat", 1, 0), ("a", 110, "treat", 0, 1),
                                    ("b", 120, "control", 0, 0), ("c", 130, "control", 0, 1)])
        d = {r["arm"]: r for r in rsi_tool.decision_summary(work)}
        self.assertEqual(d["treat"], {"arm": "treat", "stops": 2, "nudged": 1, "sessions": 1,
                                      "evidence_already_present": 1, "last_ts": 110})
        self.assertEqual(d["control"]["sessions"], 2)

    def test_since_hours_filters(self):
        work = make_work(self.tmp, [("a", 0, "treat", 1, 0), ("b", 7200, "treat", 1, 0)])
        out = rsi_tool.status(work, since_hours=1, now=7300)
        self.assertEqual(out["decisions"][0]["stops"], 1)

    def test_tool_is_read_only(self):
        work = make_work(self.tmp, [("a", 1, "treat", 1, 0)])
        before = {p: p.stat().st_mtime_ns for p in work.rglob("*")}
        os.environ["RSI_WORK_DIR"] = str(work)
        try:
            out = json.loads(rsi_tool.handle_rsi_status({}))
        finally:
            del os.environ["RSI_WORK_DIR"]
        self.assertEqual(out["model"]["version"], "v1")
        self.assertEqual({p: p.stat().st_mtime_ns for p in work.rglob("*")}, before)
        self.assertFalse((work / "data.db-journal").exists())

    def test_empty_work_dir(self):
        out = rsi_tool.status(self.tmp)
        self.assertIsNone(out["model"])
        self.assertEqual(out["decisions"], [])

    def test_errors_become_json(self):
        (self.tmp / "current.json").write_text(json.dumps({"version": "missing"}))
        os.environ["RSI_WORK_DIR"] = str(self.tmp)
        try:
            out = json.loads(rsi_tool.handle_rsi_status({}))
        finally:
            del os.environ["RSI_WORK_DIR"]
        self.assertIn("FileNotFoundError", out["error"])

    def test_schema_matches_manifest(self):
        manifest = (ROOT / "plugin.yaml").read_text()
        self.assertIn(f"- {rsi_tool.TOOL_NAME}", manifest)
        self.assertEqual(rsi_tool.SCHEMA["name"], rsi_tool.TOOL_NAME)


if __name__ == "__main__":
    unittest.main()
