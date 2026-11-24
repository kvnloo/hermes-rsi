"""rsi_status: one read-only tool over the plugin's real JEPA/RSI artifacts.

It answers "what model is live and is the A/B doing anything?" from the files the
sidecar and the stop gate already write under plugin-data/rsi/:

- current.json            -> the retained model version
- models/<v>/card.json    -> JEPA arm, training size and frozen-harness scores (T1/T2/T3)
- data.db `decisions`     -> per-arm stop-gate decisions logged by pre_verify

Stdlib only. It never writes: the decision DB is opened read-only (and, if the
filesystem refuses even that, as an immutable snapshot).
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

TOOL_NAME = "rsi_status"

SCHEMA = {
    "name": TOOL_NAME,
    "description": (
        "Read the RSI stop gate's current state: which JEPA world-model version is live, the frozen-harness "
        "scores it was retained on (T1 retrieval vs baselines, T2 failure-mode accuracy, T3 gate AUC), and the live "
        "A/B decision counts per arm (stops seen, nudges fired, sessions). Read-only; starts no training or GPU job."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "since_hours": {
                "type": "number",
                "description": "Only count A/B decisions from the last N hours. Omit for all decisions.",
            },
        },
        "additionalProperties": False,
    },
}


def _work_dir() -> Path:
    override = os.environ.get("RSI_WORK_DIR")
    if override:
        return Path(override).expanduser()
    from plugins.plugin_storage import plugin_data_dir  # only importable inside Hermes
    return plugin_data_dir("rsi")


def _connect_ro(db: Path) -> sqlite3.Connection:
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        conn.execute("SELECT 1 FROM sqlite_master LIMIT 1")
        return conn
    except sqlite3.OperationalError:
        # Sandboxed callers may be refused the lock files that mode=ro still touches.
        return sqlite3.connect(f"file:{db}?immutable=1", uri=True)


def _round(v):
    return round(v, 4) if isinstance(v, float) else v


def model_summary(work: Path) -> dict | None:
    cur = work / "current.json"
    if not cur.exists():
        return None
    version = json.loads(cur.read_text())["version"]
    card = json.loads((work / "models" / version / "card.json").read_text())
    harness = card.get("harness", {})
    out = {
        "version": version,
        "arm": card.get("arm"),
        "encoder": card.get("encoder"),
        "turns": card.get("turns"),
        "corrections": card.get("corrections"),
        "test_turns": harness.get("test"),
        "correction_rate_test": _round(harness.get("correction_rate_test")),
    }
    for key in ("T1_retrieval", "T2_mode", "T3_gate"):  # first number of each arm: T1 cosine, T2 top-1, T3 AUC
        block = harness.get(key)
        if isinstance(block, dict):  # {arm_name: [mean, ...]} -> {arm_name: mean}
            out[key] = {k: _round(v[0] if isinstance(v, list) else v) for k, v in block.items()}
    return out


def decision_summary(work: Path, since_ts: float | None = None) -> list[dict]:
    db = work / "data.db"
    if not db.exists():
        return []
    conn = _connect_ro(db)
    try:
        has = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='decisions'").fetchone()
        if not has:
            return []
        where, params = ("WHERE ts >= ?", (since_ts,)) if since_ts is not None else ("", ())
        rows = conn.execute(
            f"SELECT arm, count(*), coalesce(sum(fired),0), count(DISTINCT session_id), "
            f"coalesce(sum(evidence_present),0), max(ts) FROM decisions {where} GROUP BY arm ORDER BY arm",
            params).fetchall()
    finally:
        conn.close()
    return [{"arm": a, "stops": n, "nudged": f, "sessions": s, "evidence_already_present": e, "last_ts": t}
            for a, n, f, s, e, t in rows]


def status(work: Path, since_hours: float | None = None, now: float | None = None) -> dict:
    import time
    since_ts = None
    if since_hours is not None:
        since_ts = (now if now is not None else time.time()) - float(since_hours) * 3600
    return {"work_dir": str(work), "model": model_summary(work),
            "decisions": decision_summary(work, since_ts), "since_hours": since_hours}


def handle_rsi_status(args: dict | None = None, **_kw) -> str:
    args = args or {}
    try:
        return json.dumps(status(_work_dir(), args.get("since_hours")))
    except Exception as exc:  # a tool must return an error string, not raise into the agent loop
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})
