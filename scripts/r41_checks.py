"""r41 checks: injection prefixes, duplicate split, turns.jsonl range. usage: python -I r41_checks.py <tsv> <work>"""
import csv, re, sys, json, random, collections
rows = list(csv.DictReader(open(sys.argv[1]), delimiter="\t"))
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
print("inj prefixes:", collections.Counter(r["text"][:40] for r in rows if INJ.match(r["text"])).most_common(8))
print("text len max", max(len(r["text"]) for r in rows), "n>=395", sum(len(r["text"]) >= 395 for r in rows))
norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
first = {}; same = later = 0; sess_diff = 0
for r in rows:
    if INJ.match(r["text"]): continue
    k = norm(r["text"])
    if k in first:
        f = first[k]
        if f["session_id"] != r["session_id"]: sess_diff += 1
        elif f["cst"] == r["cst"]: same += 1
        else: later += 1
    else: first[k] = r
print("dups: same sess same ts", same, "same sess later ts", later, "other session", sess_diff)
random.seed(1)
cl = [r for r in first.values()]
for r in random.sample(cl, 15): print("CLEAN:", r["text"][:110].replace("\n", " "))
mn = min(json.loads(l)["started"] for l in open(sys.argv[2] + "/turns.jsonl")); print("turns.jsonl min started", mn)
