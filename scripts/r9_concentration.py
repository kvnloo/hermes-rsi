import sqlite3, json, re, collections, datetime
DB = "file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro"
c = sqlite3.connect(DB, uri=True)
now = c.execute("select max(started_at) from sessions").fetchone()[0]
t0 = now - 7 * 86400
rows = c.execute(
    "select id,source,model,started_at,coalesce(estimated_cost_usd,0),"
    "coalesce(input_tokens,0)+coalesce(cache_read_tokens,0)+coalesce(cache_write_tokens,0)+coalesce(output_tokens,0)"
    " from sessions where started_at>=?", (t0,)).fetchall()
info = {r[0]: r for r in c.execute("select id,source,title,parent_session_id,model_config from sessions")}


def parent(i):
    r = info.get(i)
    if not r:
        return None
    if r[3]:
        return r[3]
    try:
        return json.loads(r[4] or "{}").get("_delegate_from")
    except Exception:
        return None


def root(i):
    seen = set()
    while True:
        p = parent(i)
        if not p or p in seen or p not in info:
            return i
        seen.add(i)
        i = p


def key(rid):
    r = info[rid]
    src, t = r[1], r[2] or ""
    if src == "cron":
        return "cron:" + (t.split(" · ")[0] if t else "(untitled)")
    if src == "kanban":
        m = re.match(r"\[(\w+)", t)
        return "kanban:" + (m.group(1) if m else "other")
    return src + ":*"


recs = []
for r in rows:
    if not (r[2] and r[2].startswith("claude-opus")):
        continue
    rt = root(r[0])
    recs.append((key(rt), info[rt][1], r[3], r[4], r[5], r[0] != rt))
# recs: key, rootsrc, t, cost, tokens, ischild
cs = sorted(recs, key=lambda x: x[2])
tot = sum(x[3] for x in cs)
acc = 0
mid = cs[0][2]
for x in cs:
    acc += x[3]
    if acc >= tot / 2:
        mid = x[2]
        break


def day(t):
    return datetime.datetime.fromtimestamp(t, datetime.UTC).strftime("%m-%d")


E = [x for x in recs if x[2] < mid]
L = [x for x in recs if x[2] >= mid]
print("window", day(t0), day(now), "mid", day(mid), "early n", len(E), "late n", len(L), "late days", (now - mid) / 86400)
days = collections.defaultdict(set)
for x in E:
    days[x[0]].add(day(x[2]))


def agg(R, idx):
    d = collections.defaultdict(float)
    for x in R:
        d[x[0]] += x[idx]
    return d


for idx, name in ((3, "cost"), (4, "tokens")):
    ec, lc = agg(E, idx), agg(L, idx)
    lt = sum(lc.values())
    elig = [k for k in ec if len(days[k]) >= 3]
    for K in (5, 10, 20):
        top = sorted(elig, key=lambda k: -ec[k])[:K]
        orc = sorted(lc.values(), reverse=True)[:K]
        print(name, "K", K, "late share mined %.3f oracle %.3f early share %.3f" % (
            sum(lc.get(k, 0) for k in top) / lt, sum(orc) / lt, sum(ec[k] for k in top) / sum(ec.values())))
    if idx == 3:
        span = (now - mid) / 86400
        for k in sorted(elig, key=lambda k: -ec[k])[:10]:
            n = sum(1 for x in L if x[0] == k and not x[5])
            ch = sum(1 for x in L if x[0] == k and x[5])
            print("  %-34s early$%6.0f late$%6.0f late/day$%6.1f roots %3d children %3d eligdays %d" % (
                k, ec[k], lc.get(k, 0), lc.get(k, 0) / span, n, ch, len(days[k])))
    cls = collections.defaultdict(float)
    for x in L:
        cls[x[1]] += x[idx]
    print(name, "late by root source", {k: round(v / lt, 3) for k, v in cls.items()})
    print(name, "automated-root late share %.3f" % (sum(v for k, v in lc.items() if k.startswith(("cron:", "kanban:"))) / lt), "late total", round(lt))
ec, lc = agg(E, 3), agg(L, 3)
lt = sum(lc.values())
elig = [k for k in ec if len(days[k]) >= 3 and k.startswith("cron:")]
print("POST-HOC pinnable named-cron keys only (lumps gui:*/kanban:other/oneshot excluded), eligible", len(elig))
for K in (3, 5, 10):
    top = sorted(elig, key=lambda k: -ec[k])[:K]
    orc = sorted((v for k, v in lc.items() if k.startswith("cron:")), reverse=True)[:K]
    print("K", K, "late share mined %.3f oracle %.3f early %.3f" % (
        sum(lc.get(k, 0) for k in top) / lt, sum(orc) / lt, sum(ec[k] for k in top) / sum(ec.values())))
print("children share of late cost %.3f" % (sum(x[3] for x in L if x[5]) / sum(x[3] for x in L)))
print("distinct keys early/late", len(set(x[0] for x in E)), len(set(x[0] for x in L)))
