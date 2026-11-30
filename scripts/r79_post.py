"""r79 post hoc (after numbers seen): cross-tab, distinct count, and matched-span hand-check for B. Read-only."""
import json, random, re, collections, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts")
src = open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r79_parse.py").read().split("calls = {}")[0]
exec(src.replace('OUT = ', 'OUT0 = '))
calls = {}
for sid, tc in db.execute("select session_id, tool_calls from messages where role='assistant' and tool_calls is not null"):
    try:
        lst = json.loads(tc)
    except Exception:
        continue
    for c in (lst if isinstance(lst, list) else []):
        f = c.get("function", {}) if isinstance(c, dict) else {}
        if f.get("name") != "terminal":
            continue
        try:
            a = json.loads(f.get("arguments") or "{}")
        except Exception:
            continue
        cmd = a.get("command") or ""
        if RX.search(cmd) and ANCH.match(head(cmd)):
            calls[(sid, c.get("id"))] = cmd
seen = {}
for sid, cid, content in db.execute("select session_id, tool_call_id, content from messages where role='tool' and tool_name='terminal'"):
    if (sid, cid) in calls and (sid, cid) not in seen:
        seen[(sid, cid)] = content or ""
print("distinct B calls", len(calls), "with result", len(seen))
tab = collections.Counter()
items = []
for k, content in seen.items():
    try:
        j = json.loads(content)
        o, ec = j.get("output") or "", j.get("exit_code")
    except Exception:
        o, ec = content, None
    lab = parse(o)
    ecl = "null" if ec is None else ("0" if ec == 0 else "nz")
    tab[(lab, ecl)] += 1
    items.append((lab, o, calls[k]))
for k in sorted(tab):
    print(k, tab[k])
random.seed(7)
parsed = [i for i in items if i[0] != "UNPARSED"]
for n, (lab, o, cmd) in enumerate(random.sample(parsed, 30)):
    m = None
    for rx in (FAILN, FAILX, PASSX):
        for mm in rx.finditer(o):
            if lab == "FAIL" and rx is PASSX:
                continue
            if rx is FAILN and int(mm.group(1)) == 0:
                continue
            m = mm
            break
        if m:
            break
    sp = o[max(0, m.start() - 120): m.end() + 120].replace("\n", " / ") if m else "NOSPAN"
    print(n, lab, "|", cmd[-60:].replace("\n", " "), "|", sp)
