import json, pickle, re, sys, zlib, collections
from pathlib import Path
import numpy as np
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())
tr = [r for r in rows if r["cts"] <= sp["until"] and r["started"] < sp["cutoff"]]
FR = re.compile(r"(?s)^(?!.*\b(ssh|scp|rsync)\b).*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)|\bmdfind\b")
def parse(r):
    try:
        d = json.loads(r["args"]); return str(d.get("command") or d.get("code") or ""), d.get("timeout"), bool(d.get("background"))
    except Exception:
        return r["args"], None, False
def fam(c):
    if re.search(r"\b(ssh|scp|rsync)\b", c): return "ssh"
    if re.search(r"\b(sleep\s+\d{2,}|poll|wait)\b", c): return "sleep_poll"
    if re.search(r"\b(find|grep -r\w*|rg|du|mdfind|ls -R)\b", c): return "scan"
    if re.search(r"\b(python3?|node|bash|sh|\./\S+)\b", c): return "job_script"
    return "other"
def norm(c):
    for _ in range(3):
        c = re.sub(r"^\s*(cd\s+\S+\s*(&&|;)\s*)+", "", c)
        c = re.sub(r"^\s*(sudo\s+|env\s+|(\w+=\S+\s+)+|timeout\s+\d+\S*\s+)", "", c)
    return c
def keys(r):
    c, to, bg = parse(r); tb = "none" if not to else ("le120" if float(to) <= 120 else "gt120"); c = norm(c)
    toks = c.split(); w = toks[0].split("/")[-1][:20] if toks else ""
    p = next((t for t in toks[1:] if t.startswith(("/", "~", "$HOME"))), "")
    p = "/".join(p.strip("\"'").split("/")[:4])[:40]
    coarse = (r["tool"], fam(c), w, tb, bg)
    return coarse + (p,), coarse
def isfr(r): return r["tool"] == "terminal" and bool(FR.search(parse(r)[0]))
y = np.array([r["cls"] == "tool_timeout" for r in tr]); fr = np.array([isfr(r) for r in tr])
gap = np.array([r["gap"] for r in tr]) / 3600
K = [keys(r) for r in tr]
fold = np.array([zlib.crc32(f'{r["profile"]}/{r["sid"]}'.encode()) % 5 for r in tr])
def run(excl_fr, cap):
    score = np.zeros(len(tr))
    for f in range(5):
        n = collections.Counter(); h = collections.Counter()
        for i in np.where(fold != f)[0]:
            if excl_fr and fr[i]: continue
            for k in K[i]: n[k] += 1; h[k] += int(y[i])
        for i in np.where(fold == f)[0]:
            fk, ck = K[i]
            k = fk if n[fk] >= 15 else ck
            score[i] = h[k] / n[k] if n[k] >= 15 else 0.0
    ok = score >= 0.25
    if excl_fr: ok &= ~fr
    idx = np.where(ok)[0]
    if cap is not None and len(idx) > cap: idx = idx[np.argsort(-score[idx], kind="stable")[:cap]]
    fire = np.zeros(len(tr), bool); fire[idx] = True; return fire
cap = int(0.005 * len(tr))
out = dict(train_calls=len(tr), cap=cap, pos=int(y.sum()), pos_fr=int((y & fr).sum()), pos_nonfr=int((y & ~fr).sum()),
           hours_fr=float(gap[y & fr].sum()), hours_nonfr=float(gap[y & ~fr].sum()))
f1 = run(False, None); out["G1"] = dict(fires=int(f1.sum()), fr_pos_hit=int((f1 & y & fr).sum()), recall_fr=float((f1 & y & fr).sum() / max(1, (y & fr).sum())))
f2 = run(True, cap); hh = f2 & y
out["G2"] = dict(fires=int(f2.sum()), hits=int(hh.sum()), prec=float(hh.sum() / max(1, f2.sum())), hours=float(gap[hh].sum()), recall_nonfr=float(hh.sum() / max(1, (y & ~fr).sum())))
f3 = run(True, None); h3 = f3 & y
out["G2_uncapped"] = dict(fires=int(f3.sum()), hits=int(h3.sum()), prec=float(h3.sum() / max(1, f3.sum())))
out["hit_keys"] = collections.Counter(str(K[i][0][:5]) + "|" + K[i][0][5] for i in np.where(hh)[0]).most_common(10)
out["gate"] = dict(G1=out["G1"]["recall_fr"] >= 0.30, G2=bool(out["G2"]["hits"] >= 25 and out["G2"]["prec"] >= 0.25))
print(json.dumps(out, indent=1)); Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
