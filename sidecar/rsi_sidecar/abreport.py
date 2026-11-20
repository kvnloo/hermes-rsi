"""A/B outcome: did sessions that got the nudge draw fewer corrections?

Unit = one stop-gate decision (first per session per minute, so a nudge-and-refire
turn counts once). Outcome = the human's next message in that session after the
decision, labeled by the same judge as training. Arms are fixed per session by hash.
"""
from __future__ import annotations

import math
import sqlite3
from pathlib import Path

from . import labels as L
from .sources import HumanFilter, Turn


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def report(work: Path, state_db: Path) -> str:
    dec = sqlite3.connect(work / "data.db")
    # Arms differ only where the evidence was missing (treat nudges there, control does not), so compare there.
    rows = dec.execute("SELECT session_id, ts, arm, reply_tail FROM decisions WHERE evidence_present = 0 "
                       "ORDER BY session_id, ts").fetchall()
    st = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
    human = HumanFilter(t for (t,) in st.execute("select substr(content,1,200) from messages where role='user'"))
    units, last = [], {}
    for sid, ts, arm, tail in rows:
        if ts - last.get(sid, -1e9) < 60:
            continue
        last[sid] = ts
        nxt = None
        for (content,) in st.execute("select content from messages where session_id=? and role='user' and timestamp>? "
                                     "order by timestamp", (sid, ts)):
            nxt = human(content or "")
            if nxt:
                break
        if nxt:
            units.append((arm, Turn(sid, "hermes", "", "", tail or "", [], nxt)))
    pending = sum(1 for _ in rows) - len(units)
    path = work / "ab_labels.json"
    L.label([t for _, t in units], path)
    labels = L.load(path)
    lines = [f"decisions={len(rows)} with a human follow-up={len(units)} (others: no reply yet, or duplicates)"]
    stats = {}
    for arm in ("treat", "control"):
        ys = [labels[t.key] for a, t in units if a == arm and t.key in labels]
        k, n = sum(ys), len(ys)
        stats[arm] = (k, n)
        lo, hi = wilson(k, n)
        lines.append(f"  {arm:8s} corrections {k}/{n} = {k / n if n else float('nan'):.3f}  95% CI [{lo:.3f},{hi:.3f}]")
    (kt, nt), (kc, nc) = stats["treat"], stats["control"]
    if nt and nc:
        p = (kt + kc) / (nt + nc)
        se = math.sqrt(p * (1 - p) * (1 / nt + 1 / nc)) or float("inf")
        z = (kt / nt - kc / nc) / se
        lines.append(f"  difference treat-control = {kt / nt - kc / nc:+.3f}  z={z:.2f}  "
                     f"(offline baseline correction rate 0.32; need roughly 300 per arm to see a 10-point drop)")
    return "\n".join(lines)
