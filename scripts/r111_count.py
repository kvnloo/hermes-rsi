"""r111: counts only (no scoring, no labeling). Profile of p7 labelled turns and of unlabelled pools, by sid -> sessions.id.
usage: python -I r111_count.py <work_root> <out.json>"""
import collections, json, math, os, sqlite3, sys
from pathlib import Path

root = Path(sys.argv[1])
P = ["tek", "poteto", "pc"]
sids = {}
for p in P:
    path = os.path.expanduser("~/.hermes/profiles/") + p + "/state.db"
    c = sqlite3.connect("file:" + path + "?mode=ro&immutable=1", uri=True)
    sids[p] = {r[0] for r in c.execute("select id from sessions")}
    c.close()


def prof(s):
    return "+".join(p for p in P if s in sids[p]) or "none"


def load(f):
    return [json.loads(l) for l in open(f)]


def key(r):
    sys.path.insert(0, str(root.parent / "wt/velocity/sidecar"))
    from rsi_sidecar.sources import Turn
    return Turn.from_json(json.dumps(r)).key


frozen = load(root / "velocity/turns.jsonl")
frozen_sids = {r["sid"] for r in frozen}
res = {}
lab = json.load(open(root / "p7/labels.json"))
for name, f in [("p7_turns", "p7/turns.jsonl"), ("p7_pool_order", "p7/pool_order.jsonl"), ("r8_new", "velocity/r8/new_turns.jsonl")]:
    rows = load(root / f)
    out = {"rows": len(rows), "fields": sorted(rows[0])}
    if "sid" in rows[0]:
        by = collections.defaultdict(lambda: collections.Counter())
        ss = collections.defaultdict(set)
        for r in rows:
            p = prof(r["sid"])
            by[p]["turns"] += 1
            by[p]["in_frozen_sid"] += r["sid"] in frozen_sids
            ss[p].add(r["sid"])
            if name != "p7_pool_order":
                k = key(r)
                if k in lab:
                    by[p]["labelled"] += 1
                    by[p]["pos"] += lab[k]
        out["by_profile"] = {p: dict(v, sessions=len(ss[p])) for p, v in by.items()}
    res[name] = out
res["p7_labels"] = len(lab)

# required n for "AUC CI lower > 0.5": scale r33 (n=300, session-bootstrap CI 0.475..0.633) as SE ~ 1/sqrt(n)
se300 = (0.633 - 0.475) / (2 * 1.96)
need = {}
for auc in (0.55, 0.554, 0.57, 0.60):
    for power, z in ((0.5, 0.0), (0.8, 0.8416)):
        n = 300 * (se300 * (1.96 + z) / (auc - 0.5)) ** 2
        need[f"auc{auc}_power{power}"] = {"n": math.ceil(n), "rounds_at_180": math.ceil(n / 180)}
res["se_at_300"] = se300
res["need"] = need
# gap vs frozen test (CI 0.503..0.601, fixed n): floor of the gap SE with infinite external labels
res["gap_se_floor"] = (0.601 - 0.503) / (2 * 1.96)
Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
