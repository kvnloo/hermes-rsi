"""r30 post hoc positive control, TRAIN rows only: does the r30 miner rediscover find_root if not excluded?"""
import json, pickle, re, collections
from pathlib import Path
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
def first(c):
    c = re.sub(r"^\s*(cd\s+\S+\s*(&&|;)\s*)+", "", c)
    c = re.sub(r"^\s*(sudo\s+|env\s+|(\w+=\S+\s+)+)", "", c)
    m = re.match(r"\s*(\S+)", c); return (m.group(1) if m else "")[:30]
def key(r):
    c, to, bg = parse(r)
    tb = "none" if not to else ("le120" if float(to) <= 120 else "gt120")
    return (r["tool"], fam(c), first(c), tb, bg)
isfr = lambda r: r["tool"] == "terminal" and bool(FR.search(parse(r)[0]))
n = collections.Counter(); h = collections.Counter()
for r in tr:
    k = key(r); n[k] += 1; h[k] += int(r["cls"] == "tool_timeout")
rules = [(k, n[k], h[k]) for k in n if n[k] >= 15 and h[k] / n[k] >= 0.30]
print("control rules (find_root NOT excluded):", len(rules), rules[:10])
fk = collections.Counter(key(r) for r in tr if isfr(r))
print("train find_root rows", sum(fk.values()), "hits", sum(1 for r in tr if isfr(r) and r["cls"] == "tool_timeout"))
print("top find_root keys (key, n, hits):", [(k, n[k], h[k]) for k, _ in fk.most_common(6)])
