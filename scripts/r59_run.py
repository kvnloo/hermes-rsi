import sqlite3, re, json, collections, statistics
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)


def norm(e):
    e = re.sub(r"/[^ '\"]+", "<P>", e)
    return re.sub(r"\d+", "N", e)


def fam(e):
    m = re.search(r"(/[^ '\"]+)", e)
    if not m:
        return None
    return "/".join(m.group(1).split("/")[:5])


Q = "select id,session_id,tool_call_id,timestamp,content from messages where role='tool' and tool_name='read_file' and "
rows = c.execute(Q + "content like '%same_tool_failure%'").fetchall()
ep = [r for r in rows if "same_tool_failure_warning; count=3" in r[4]]
hs = c.execute("select id,session_id,tool_call_id,timestamp,content,tool_name from messages where role='tool' and content like '%[Tool loop%same_tool_failure_hard_stop%'").fetchall()
hs_rf = [r for r in hs if r[5] == "read_file"]
print("episodes", len(ep), "sessions", len({r[1] for r in ep}), "hard stops all", len(hs), "read_file", len(hs_rf))


def batch(r):
    for (tc,) in c.execute("select tool_calls from messages where session_id=? and role='assistant' and tool_calls like ?", (r[1], "%" + r[2] + "%")):
        try:
            L = json.loads(tc)
        except Exception:
            continue
        return sum(1 for x in L if x.get("function", {}).get("name") == "read_file")
    return None


def report(name, R):
    ok = [x for x in (batch(r) for r in R) if x is not None]
    print(name, "N", len(R), "asst msg found", len(ok), "batch>=3", sum(1 for x in ok if x >= 3), "dist", collections.Counter(ok).most_common(6))


report("episodes", ep)
report("hardstop_rf", hs_rf)


def err(r):
    m = re.search(r'"error":\s*"([^"]*)"', r[4].split("[Tool loop")[0])
    return m.group(1) if m else None


ne = [err(r) for r in ep]
print("ep err none", sum(1 for e in ne if e is None))
cn = collections.Counter(norm(e) for e in ne if e)
cf = collections.Counter(fam(e) for e in ne if e)
print("ep norm top", cn.most_common(3))
print("ep fam top", cf.most_common(5), "share", cf.most_common(1)[0][1] / max(1, sum(cf.values())))
mn = min(r[3] for r in ep)
base = [r for r in c.execute(Q + "content like '%\"error\":%' and content not like '%[Tool loop%'").fetchall() if r[3] >= mn]
be = [e for e in (err(r) for r in base) if e]
bf = collections.Counter(fam(e) for e in be)
bn = collections.Counter(norm(e) for e in be)
print("baseline N", len(be), "sessions", len({r[1] for r in base}), "norm top", bn.most_common(2), "fam top", bf.most_common(4),
      "share", bf.most_common(1)[0][1] / max(1, sum(bf.values())) if bf else None)
gaps = []
for r in hs:
    nx = c.execute("select min(timestamp) from messages where session_id=? and timestamp>?", (r[1], r[3])).fetchone()[0]
    gaps.append(None if nx is None else nx - r[3])
g = [x for x in gaps if x is not None]
print("hardstop gaps n", len(g), "none", len(gaps) - len(g), "median", statistics.median(g) if g else None, "sum_h", sum(g) / 3600, "max", max(g) if g else None)
sess = {r[1] for r in ep}
par = collections.Counter()
src = collections.Counter()
for s in sess:
    p, sr = c.execute("select parent_session_id,source from sessions where id=?", (s,)).fetchone()
    par[p] += 1
    src[sr] += 1
print("parent top", par.most_common(4), "source", src.most_common(4))
print("shared>=5 share", sum(v for k, v in par.items() if v >= 5 and k) / max(1, len(sess)))
print("time range ep", min(r[3] for r in ep), max(r[3] for r in ep))
