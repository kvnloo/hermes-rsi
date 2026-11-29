import sqlite3, json, random, statistics as st

random.seed(7)
J = json.load(open("tracks/tokenomics/results/r7_join.json"))
rows, sess = J["rows"], J["sess"]
first = {}
for r in sorted(rows, key=lambda r: r[6]):
    first.setdefault(r[0], r)
dbs = {}
res = []
for sid, r in first.items():
    if sid not in sess:
        continue
    prof = sess[sid][0]
    if prof not in dbs:
        dbs[prof] = sqlite3.connect("file:/Users/kvn/.hermes/profiles/" + prof + "/state.db?mode=ro", uri=True)
    c = dbs[prof]
    ts = r[6]
    a = c.execute(
        "select count(*), coalesce(sum(token_count),0) from messages where session_id=? and role='assistant' and timestamp>?",
        (sid, ts)).fetchone()
    t = c.execute(
        "select count(*) from messages where session_id=? and role='tool' and timestamp>?", (sid, ts)).fetchone()
    pre = c.execute(
        "select count(*) from messages where session_id=? and role='assistant' and timestamp<=?", (sid, ts)).fetchone()
    res.append(dict(sid=sid, arm=r[1], fired=r[2], ev=r[3], plat=r[4], model=r[5], post_calls=a[0], post_tok=a[1],
                    post_tool=t[0], pre_calls=pre[0]))
json.dump(res, open("tracks/tokenomics/results/r7_outcomes.json", "w"))


def stratum(f):
    return [x for x in res if f(x)]


def boot(a, b, n=5000):
    d = []
    for _ in range(n):
        aa = [random.choice(a) for _ in a]
        bb = [random.choice(b) for _ in b]
        d.append(st.mean(aa) - st.mean(bb))
    d.sort()
    return d[int(.025 * n)], d[int(.975 * n)]


def report(name, f, key="post_calls"):
    t = [x[key] for x in stratum(lambda x: f(x) and x["arm"] == "treat" and x["fired"] == 1)]
    c = [x[key] for x in stratum(lambda x: f(x) and x["arm"] == "control" and x["ev"] == 0)]
    if len(t) < 2 or len(c) < 2:
        print(name, key, "n", len(t), len(c)); return
    lo, hi = boot(t, c)
    print(name, key, "nT", len(t), "nC", len(c), "meanT %.2f meanC %.2f diff %.2f CI %.2f..%.2f medT %s medC %s" % (
        st.mean(t), st.mean(c), st.mean(t) - st.mean(c), lo, hi, st.median(t), st.median(c)))


for key in ["post_calls", "post_tool", "post_tok"]:
    report("kanban-opus", lambda x: x["plat"] == "kanban" and x["model"] == "claude-opus-5-5", key)
    report("all-fired", lambda x: True, key)
# balance check: pre-decision calls
report("kanban-opus-PRE(balance)", lambda x: x["plat"] == "kanban" and x["model"] == "claude-opus-5-5", "pre_calls")
