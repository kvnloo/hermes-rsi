import sqlite3, json, re, shlex, calendar, time, collections
END = calendar.timegm(time.strptime("2026-11-29 23:10", "%Y-%m-%d %H:%M"))
CUT = calendar.timegm(time.strptime("2026-11-27 00:00", "%Y-%m-%d %H:%M"))
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
parent = dict(c.execute("select id, parent_session_id from sessions"))
def root(s):
    n = 0
    while parent.get(s) and n < 20:
        s = parent[s]; n += 1
    return s
cmds = {}
for sid, tc in c.execute("select session_id, tool_calls from messages where role='assistant' and tool_calls like '%terminal%'"):
    try: lst = json.loads(tc)
    except Exception: continue
    for t in lst:
        f = t.get("function", {})
        if f.get("name") == "terminal":
            try: a = json.loads(f.get("arguments") or "{}")
            except Exception: a = {}
            cmds[t.get("id") or t.get("call_id")] = a.get("command", "") or ""
def sig(cmd):
    s = cmd.strip()
    for _ in range(5):
        s2 = re.sub(r'^cd\s+\S+\s*(&&|;)\s*', '', s)
        s2 = re.sub(r'^(\w+=\S*\s+)+', '', s2)
        s2 = re.sub(r'^(sudo|time|nohup)\s+', '', s2)
        s2 = re.sub(r'^timeout\s+\S+\s+', '', s2)
        if s2 == s: break
        s = s2
    try: toks = shlex.split(s, posix=True)
    except Exception: toks = s.split()
    if not toks: return ""
    h = toks[0].split("/")[-1].lower()
    nxt = next((t for t in toks[1:] if not t.startswith("-")), "")
    nxt = nxt.split("/")[-1].lower()[:20] if h not in ("bash", "sh", "zsh") else ""
    return (h + " " + nxt).strip()
rows = c.execute("select session_id, tool_call_id, timestamp, content from messages where role='tool' and tool_name='terminal' and timestamp<=? order by timestamp", (END,)).fetchall()
eps = []; last = {}
for sid, cid, ts, ct in rows:
    if "same_tool_failure_warning; count=3" in (ct or ""):
        if sid in last and ts - last[sid] <= 15:
            last[sid] = ts; continue
        last[sid] = ts; eps.append((sid, cid, ts, ct))
epids = {e[1] for e in eps}
def ex(ct):
    m = re.search(r'"exit_code":\s*(-?\d+)', ct or ""); return m.group(1) if m else "?"
early = [e for e in eps if e[2] < CUT]; held = [e for e in eps if e[2] >= CUT]
print("episodes total", len(eps), "early", len(early), "held", len(held))
perday = collections.Counter(time.strftime("%m-%d", time.gmtime(e[2])) for e in eps); print("perday", sorted(perday.items()))
print("held root sessions", len({root(e[0]) for e in held}), "early roots", len({root(e[0]) for e in early}))
ms = collections.defaultdict(lambda: [0, set()])
for sid, cid, ts, ct in early:
    s = sig(cmds.get(cid, "")); ms[s][0] += 1; ms[s][1].add(root(sid))
mined = {s for s, (n, r) in ms.items() if n >= 2 and len(r) >= 2 and s}
print("early sigs top", sorted(((n, len(r), s) for s, (n, r) in ms.items()), reverse=True)[:12])
print("mined set", sorted(mined))
hrows = [r for r in rows if r[2] >= CUT]
flag = sum(1 for r in hrows if sig(cmds.get(r[1], "")) in mined)
flag_ne = sum(1 for r in hrows if r[1] not in epids and sig(cmds.get(r[1], "")) in mined)
hit = [e for e in held if sig(cmds.get(e[1], "")) in mined]
print("held terminal calls", len(hrows), "flagged", flag, "rate %.4f" % (flag / len(hrows)), "flagged non-episode", flag_ne)
rec = len(hit) / max(1, len(held)); rate = flag / len(hrows)
print("recall %d/%d = %.3f ; lift %.1f ; matched roots %d" % (len(hit), len(held), rec, rec / rate if rate else 0, len({root(e[0]) for e in hit})))
print("matched exit codes", collections.Counter(ex(e[3]) for e in hit))
print("held trigger sigs top", collections.Counter(sig(cmds.get(e[1], "")) for e in held).most_common(10))
print("missing cmd in held", sum(1 for e in held if e[1] not in cmds))
import math
n=len(held); k=len(hit); z=1.96; p=k/n
lo=(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n); hi=(p+z*z/(2*n)+z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
print("wilson 95%% for recall: %.3f-%.3f" % (lo, hi))
print("empty cmd: held calls", sum(1 for r in hrows if not cmds.get(r[1])), "of", len(hrows), "; early episodes", sum(1 for e in early if not cmds.get(e[1])))
print("max row ts", time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(max(r[2] for r in rows))), "run at", time.strftime("%H:%M:%S", time.gmtime()))
