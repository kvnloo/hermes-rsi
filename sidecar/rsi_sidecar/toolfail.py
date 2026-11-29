"""Tool-failure gate: predict, from the call alone, that a tool call will hit a recurring guard/timeout class.

Label = the tool's own error (parsed `error` field / exit 124), no LLM judge. One row per tool call.
Split = sessions that started before a cutoff (80th percentile of session start, frozen in
toolfail_split.json) train; later sessions test. Test rows that repeat a class already seen earlier in
the same session are dropped (retries the agent was already told about).
"""
from __future__ import annotations

import collections
import json
import re
import sqlite3
from pathlib import Path

import numpy as np

CLASSES = [  # (name, regex on error text), first match wins
    ("approval_timeout", r"timed out without user response"),
    ("heredoc_block", r"via heredoc"),
    ("execute_code_block", r"BLOCKED: execute_code runs arbitrary"),
    ("kevin_header", r"KEVIN.{0,30}header first"),
    ("recursive_delete_block", r"recursive delete"),
    ("script_flag_block", r"script execution via -\w+ flag|Command flagged as dangerous"),  # python -c / node -e etc.
    ("timer_guard", r"timer-guard"),
    ("sysgraph_guard", r"sysgraph[ -]guard"),
    ("leave_no_trace", r"leave-no-trace"),
    ("unresolved", r"^\[unresolved\]"),
    ("live_guard", r"^\[live-"),
    ("overwrite_refusal", r"^Refusing to overwrite"),
    ("bg_wrapper", r"Foreground command uses|long-lived server"),
    ("guard_wedge", r"pre-execution guard did not finish"),
    ("disk_floor", r"^\[disk\]"),
    ("broad_search_refusal", r"^Refusing to search"),
    ("tool_timeout", r"^Error executing tool '[a-z_]+': timed out|exit124"),
]
CLASS_RE = [(n, re.compile(r, re.S)) for n, r in CLASSES]


def classify(content: str | None) -> str | None:
    """Failure class of a tool-result message, or None. Looks only at the parsed error field."""
    if not content:
        return None
    err = ""
    try:
        d = json.loads(content)
    except Exception:
        d = None
    if isinstance(d, dict):
        err = str(d.get("error") or "")
        if not err and d.get("exit_code") == 124:
            err = "exit124"
    elif content.lstrip().startswith(("BLOCKED", "[unresolved]", "[live-", "[disk]", "Error executing tool")):
        err = content.lstrip()
    if not err:
        return None
    for name, rx in CLASS_RE:
        if rx.search(err):
            return name
    return None


def extract(db: str, profile: str) -> list[dict]:
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages "
                                  "where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts, f.get("name", ""), (f.get("arguments") or "")[:500])
        except Exception:
            continue
    src = {sid: (source, started) for sid, source, started in c.execute("select id, source, started_at from sessions")}
    rows = []
    for tcid, content in c.execute("select tool_call_id, content from messages "
                                   "where role='tool' and tool_call_id is not null and active=1"):
        if tcid not in calls:
            continue
        sid, ts, name, args = calls[tcid]
        source, started = src.get(sid, ("?", 0))
        cls = classify(content)  # full content: classify here, keep only the class
        rows.append({"tcid": tcid, "profile": profile, "sid": sid, "ts": ts, "started": started or 0, "source": source,
                     "tool": name, "args": args, "cls": cls, "unk": None if cls else unknown_sig(content)})
    return rows


def unknown_sig(content: str | None) -> str | None:
    """Normalised head of an error-looking result that no class claimed (audit only)."""
    if not content:
        return None
    try:
        d = json.loads(content)
    except Exception:
        d = None
    err = str(d.get("error") or "") if isinstance(d, dict) else (content if content.lstrip().startswith(("BLOCKED", "Error", "Refusing", "[")) else "")
    return re.sub(r"\d+|/\S+", "#", err)[:70] if err else None


def text(r: dict) -> str:
    return f"{r['tool']} {r['source']} {r['args']}"
