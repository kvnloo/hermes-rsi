# r59 follow-up (advisor checks 1-3). Deviation log: r59_run.py hard-stop matcher used 'same_tool_failure_hard_stop';
# real marker is 'same_tool_failure_halt'. Post hoc, not in prereg.
import sqlite3, json, re, collections, statistics
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)


def failed(content):
    m = re.search(r'"error":\s*"', content.split("[Tool loop")[0])
    return bool(m)


def asst_msg(sid, tcid):
    for mid, ts, tc in c.execute("select id,timestamp,tool_calls from messages where session_id=? and role='assistant' and tool_calls like ?", (sid, "%" + tcid + "%")):
        try:
            L = json.loads(tc)
        except Exception:
            continue
        return mid, ts, [x.get("id") or x.get("call_id") for x in L if x.get("function", {}).get("name") == "read_file"]
    return None


def analyse(name, R):
    nfail, tails, conts = [], [], 0
    for r in R:
        a = asst_msg(r[1], r[2])
        if a is None:
            nfail.append(None); continue
        mid, ts, ids = a
        # tool rows for those ids up to and incl episode row
        k = 0
        last_ts = r[3]
        for (cid,) in [(i,) for i in ids]:
            row = c.execute("select timestamp,content from messages where session_id=? and role='tool' and tool_call_id=? and timestamp<=?", (r[1], cid, r[3])).fetchone()
            if row and failed(row[1]):
                k += 1
        nfail.append(k)
        # post hoc: last tool row of this batch -> next assistant row
        lt = c.execute("select max(timestamp) from messages where session_id=? and role='tool' and tool_call_id in (%s)" % ",".join("?" * len(ids)), (r[1], *ids)).fetchone()[0]
        nx = c.execute("select min(timestamp) from messages where session_id=? and role='assistant' and timestamp>?", (r[1], lt)).fetchone()[0]
        tails.append(None if nx is None else nx - lt)
    ok = [x for x in nfail if x is not None]
    print(name, "N", len(R), "found", len(ok), "failed_in_msg>=3:", sum(1 for x in ok if x >= 3), "dist", sorted(collections.Counter(ok).items()))
    g = [x for x in tails if x is not None]
    print("  next-assistant gap n", len(g), "no next assistant", len(tails) - len(g), "median", round(statistics.median(g), 1) if g else None, "sum_h", round(sum(g) / 3600, 3), "max", round(max(g), 1) if g else None)


ep = [r for r in c.execute("select id,session_id,tool_call_id,timestamp,content from messages where role='tool' and tool_name='read_file' and content like '%same_tool_failure_warning; count=3%'")]
hs = [r for r in c.execute("select id,session_id,tool_call_id,timestamp,content from messages where role='tool' and tool_name='read_file' and content like '%[Tool loop hard stop%same_tool_failure_halt%'")]
analyse("episodes(count=3)", ep)
analyse("halts(read_file)", hs)
# Q2 post hoc: one directory level deeper + basename, loops vs baseline
def path(r):
    m = re.search(r'"error":\s*"File not found: ([^"]+)"', r[4].split("[Tool loop")[0])
    return m.group(1) if m else None
def dir6(p):
    return "/".join(p.split("/")[:6]) if p else None
cd = collections.Counter(dir6(path(r)) for r in ep)
cb = collections.Counter(path(r).split("/")[-1] for r in ep if path(r))
print("loop dir6 top", cd.most_common(5)); print("loop basename top", cb.most_common(6), "distinct", len(cb))
mn = min(r[3] for r in ep)
base = [r for r in c.execute("select id,session_id,tool_call_id,timestamp,content from messages where role='tool' and tool_name='read_file' and content like '%File not found%' and content not like '%[Tool loop%'") if r[3] >= mn]
bd = collections.Counter(dir6(path(r)) for r in base)
bb = collections.Counter(path(r).split("/")[-1] for r in base if path(r))
print("nonloop N", len(base), "dir6 top", bd.most_common(4), "dir6 top share", round(bd.most_common(1)[0][1] / len(base), 3))
print("nonloop basename top", bb.most_common(4))
print("loop sessions", len({r[1] for r in ep}), "per-session first-failure share of top dir6", round(cd.most_common(1)[0][1] / len(ep), 3))
