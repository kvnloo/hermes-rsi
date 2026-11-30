"""r82 shared: r79 loader pointed at the post-cut window rows (r82_rows.jsonl.gz), plus r81 pair builder."""
import hashlib, collections, json, re
import numpy as np
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r79_run.py").read().split("pos, ctrl = [], []")[0]
src = src.replace('OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r79_out.json")', 'OUT=None')
src = src.replace('"toolfail_rows.jsonl.gz"', '"r82_rows.jsonl.gz"')
src = src.replace('rows = [r for r in rows if float(r["ts"]) <= sp["until"]]', 'rows = [r for r in rows if float(r["ts"]) > sp["until"]]')
exec(src)
RES = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results")
KEYS = {"@key:timeout", "@key:background", "@key:notify"}  # frozen family (prereg)


def head(r):
    c = HEAD.sub("", cmd_of(r).replace("\\n", "\n"), count=1).strip().split()
    return c[0].split("/")[-1] if c else ""


def toks(r):
    t = set(cmd_of(r).replace("\\n", "\n").split())
    a = full.get((r["profile"], r["tcid"])) or r["args"] or ""
    try:
        d = json.loads(a)
        if isinstance(d, dict):
            t |= {"@key:" + k for k in d}
    except Exception:
        pass
    return t


for r in rows:
    r["head"] = head(r) if r["tool"] == "terminal" else ""
    r["tok"] = toks(r) if r["tool"] == "terminal" else set()
sess = collections.OrderedDict()
for i, r in enumerate(rows):
    sess.setdefault((r["profile"], r["sid"]), []).append(i)
fail, ctrl = [], []
seen = set()
for key, idxs in sess.items():
    for j, i in enumerate(idxs):
        r = rows[i]
        if r["tool"] != "terminal" or r["cls"] not in (None, "tool_timeout"):
            continue
        if r["cls"] == "tool_timeout":
            if key in seen:
                continue
            seen.add(key)
        nxt = None
        for k in range(j + 1, min(j + 4, len(idxs))):
            b = rows[idxs[k]]
            if b["cls"] is None and b["tool"] == "terminal" and b["head"] == r["head"]:
                nxt = b
                break
        if nxt is None:
            continue
        rec = dict(sess=key, head=r["head"], add=frozenset(nxt["tok"] - r["tok"]),
                   len=len(cmd_of(r)), comp=bool(re.search(r"&&|;|\|", cmd_of(r))),
                   nxt_cls=nxt["cls"], gap=(nxt["ts"] - r["ts"]))
        (fail if r["cls"] == "tool_timeout" else ctrl).append(rec)
