"""r103: count tasks of job c1129-021034-fanout run under >=2 models. Read-only; see notes_tokenomics/r103_prereg.md."""
import collections
import hashlib
import json
import re
import sqlite3

TAG = "[aodl c1129-021034-fanout]"
SINCE = 1795939800  # 2026-11-29T08:10:00Z
HEAD = re.compile(r"# Kanban task (t_[0-9a-f]{8})")
COLS = "id, source, model, parent_session_id, end_reason, api_call_count, cost_status, billing_mode, estimated_cost_usd"

for prof in ("tek", "poteto", "pc"):
    db = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{prof}/state.db?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    task = {}
    for sid, content in db.execute(
        "select session_id, content from messages where role='user' and timestamp>=? and instr(content, ?)>0 order by id",
        (SINCE, TAG),
    ):
        m = HEAD.search(content)
        if sid not in task or task[sid] is None:
            task[sid] = m.group(1) if m else None
    tagged = len(task)
    queue = list(task)
    while queue:
        p = queue.pop()
        for (c,) in db.execute("select id from sessions where parent_session_id=?", (p,)):
            if c not in task:
                task[c] = task[p]
                queue.append(c)
    rows = []
    for sid, t in task.items():
        r = dict(db.execute(f"select {COLS} from sessions where id=?", (sid,)).fetchone())
        r["task"] = t
        rows.append(r)
    by_task = collections.defaultdict(set)
    for r in rows:
        if r["task"] and r["model"] and r["end_reason"]:
            by_task[r["task"]].add(r["model"])
    count = lambda k: dict(collections.Counter(str(r[k]) for r in rows))
    print(f"== {prof}: tagged {tagged}, with descendants {len(rows)}, no task id {sum(not r['task'] for r in rows)}")
    for k in ("source", "model", "end_reason", "cost_status", "billing_mode"):
        print(k, json.dumps(count(k)))
    print("api calls", sum(r["api_call_count"] or 0 for r in rows),
          "sum estimated_cost_usd", round(sum(r["estimated_cost_usd"] or 0 for r in rows), 4))
    print("tasks", len({r["task"] for r in rows if r["task"]}), "tasks with ended session", len(by_task),
          "PRIMARY tasks with >=2 models", sum(len(v) > 1 for v in by_task.values()),
          {t: sorted(v) for t, v in by_task.items()})
    groups = collections.defaultdict(list)
    for r in db.execute(
        "select s.id, s.source, s.model, (select content from messages where session_id=s.id and role='user' "
        "order by id limit 1) c from sessions s where s.started_at>=?", (SINCE,)):
        if r["c"] and r["model"]:
            groups[hashlib.sha256(str(r["c"]).encode()).hexdigest()].append(r)
    multi = [g for g in groups.values() if len({r["model"] for r in g}) > 1]
    print("secondary: identical-first-message groups", sum(len(g) > 1 for g in groups.values()),
          "spanning >=2 models", len(multi))
    for g in sorted(multi, key=len, reverse=True)[:15]:
        print("  n", len(g), dict(collections.Counter(f"{r['source']}:{r['model']}" for r in g)),
              repr(str(g[0]["c"])[:110]))
