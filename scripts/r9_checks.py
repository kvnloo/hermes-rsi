import sqlite3, json, collections, datetime, re
exec(open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/scripts/r9_concentration.py").read().split("recs = []")[0])
# all-model rows in window with root key
allr = c.execute("select id,source,model,started_at,coalesce(estimated_cost_usd,0) from sessions where started_at>=?", (t0,)).fetchall()
unres = collections.Counter()
rows2 = []
for r in allr:
    rt = root(r[0])
    if info[rt][1] == "subagent":
        unres["early" if r[3] < (now - 3.58 * 86400) else "late"] += 1
    rows2.append((key(rt), info[rt][1], r[2] or "", r[3], r[4], r[0] != rt))
print("unresolved subagent roots", dict(unres))
mid = now - 3.5840806921047195 * 86400
L = [x for x in rows2 if x[3] >= mid]
tot = sum(x[4] for x in L)
print("late all-model total", round(tot))
byk = collections.defaultdict(lambda: collections.defaultdict(float))
for x in L:
    m = "opus" if x[2].startswith("claude-opus") else "nonopus"
    byk[x[0]][m + ("_child" if x[5] else "_own")] += x[4]
    byk[x[0]]["n_" + m] += 1
for k in sorted(byk, key=lambda k: -sum(v for kk, v in byk[k].items() if not kk.startswith("n_")))[:12]:
    d = byk[k]
    print("%-34s opus own %6.0f child %6.0f | nonopus own %5.1f child %5.1f | n opus %4d nonopus %4d" % (
        k, d["opus_own"], d["opus_child"], d["nonopus_own"], d["nonopus_child"], d["n_opus"], d["n_nonopus"]))
cls = collections.defaultdict(lambda: [0.0, 0.0])
for x in L:
    if x[2].startswith("claude-opus"):
        cls[x[1]][1 if x[5] else 0] += x[4]
print("late opus cost by root source [own, child]", {k: [round(v[0]), round(v[1])] for k, v in cls.items()})
# daily named-cron share of opus cost
dd = collections.defaultdict(lambda: [0.0, 0.0])
for x in rows2:
    if x[2].startswith("claude-opus"):
        d = datetime.datetime.fromtimestamp(x[3], datetime.UTC).strftime("%m-%d")
        dd[d][1] += x[4]
        if x[0].startswith("cron:"):
            dd[d][0] += x[4]
print("daily cron-root share of opus cost", {d: round(v[0] / v[1], 3) for d, v in sorted(dd.items())})
