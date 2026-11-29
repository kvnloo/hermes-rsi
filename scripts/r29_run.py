import gzip, json, collections
R = [json.loads(l) for l in gzip.open("/Volumes/sandbox/tek/rsi-lab/work/failures/r28_rows.jsonl.gz", "rt")]
by = collections.defaultdict(list)
for r in R:
    by[(r["profile"], r["sid"])].append(r)
gaps = []
nonext = retry_ok = n = 0
for k, v in by.items():
    v.sort(key=lambda r: r["ts"])
    for i, r in enumerate(v):
        if not r["kh"]:
            continue
        n += 1
        if i + 1 >= len(v):
            nonext += 1
            continue
        nx = v[i + 1]
        gaps.append(nx["ts"] - r["ts"])
        if not nx["kh"]:
            retry_ok += 1
gaps.sort()
c = [g for g in gaps if g <= 1800]
q = lambda a, p: a[int(p * (len(a) - 1))]
print("blocks", n, "no next call", nonext, "with next", len(gaps), "next call not a block", retry_ok)
print("gap s median", q(gaps, .5), "p75", q(gaps, .75), "p90", q(gaps, .9), "max", gaps[-1])
print("capped<=1800s n", len(c), "sum h", round(sum(c) / 3600, 2), "over cap", len(gaps) - len(c))
