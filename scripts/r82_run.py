"""r82 PREREG (committed before any number). tek state.db read-only, descriptive, outside harness.json, tek proposal only.
Parser v2.1 = r81 v2 + two bug fixes found in r81 hand-check (NOT a held-out result; neither half untouched):
 (a) rc=N rule skipped when output matches DIED (grep on missing file etc.), (b) infix 'pass N fail M' (e2e) fail>0 => FAIL.
Report flips v2->v2.1 per half; all flips printed for hand reading.
Unit = session with >=1 anchored test call labeled by v2.1 (r79 anchored rows, same selection as r81). Order: ts then tool msg id.
Primary metric: among RED-FIRST sessions (first v2.1 label FAIL, no UNPARSED anchored call before it), share that ever reach PASS
(P_green); bootstrap CI over sessions (2000, seed 82). Secondary: median anchored test calls first FAIL -> first PASS (greens only);
share of first greens whose head(cmd) equals the red command's head (same-suite); top-3 command cluster share of red-first sessions;
bounds for UNPARSED before first PASS (as PASS / as not-PASS) -> P_green lower/upper. Never-green and unlabeled reported separately.
Whole data primary, halves (md5 parity) as stability only.
EXIT bars: KEEP if red-first sessions >=40 AND 0.1 < never-green share < 0.9 AND same-suite share >=0.5 (else target unusable/not recovery).
DROP if red-first <40 or never-green outside (0.1,0.9). INCONCLUSIVE if only same-suite <0.5. Tek post 2026-11-18 only."""
import sqlite3, json, re, random, collections, hashlib, statistics

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
PRE = re.compile(r"^(cd\s+\S+\s*(&&|;)\s*|[A-Za-z_][A-Za-z0-9_]*=\S*\s+|timeout\s+\d+\s+|uv run\s+|(\S*/)?(\.venv|venv)/bin/|(\S*/)?python3?\s+-m\s+)")
ANCH = re.compile(r"^(\S*/)?(pytest|unittest|vitest|jest)\b|^(npm|yarn|pnpm)\s+(run\s+)?test\b|^go test\b|^cargo test\b|^make test\b|^npx\s+(vitest|jest)\b")
FAILN = re.compile(r"\b(\d+) (failed|errors?)\b"); FAILX = re.compile(r"FAILED|FAIL\t|test result: FAILED")
PASSX = re.compile(r"\b\d+ passed\b|^OK\s*$|^ok\s|test result: ok", re.M)
NODE = re.compile(r"(?:ℹ|#)\s*(pass|fail)\s+(\d+)"); RC = re.compile(r"\brc=(\d+)")
INFIX = re.compile(r"\bpass\s+(\d+)\s+fail\s+(\d+)")
DIED = re.compile(r"Traceback|ModuleNotFoundError|command not found|ERROR collecting|No such file|timed out|no tests ran|Permission denied", re.I)


def head(cmd):
    c = cmd.strip()
    while True:
        m = PRE.match(c)
        if not m or m.end() == 0:
            break
        c = c[m.end():]
    return c


def v1(o):
    for m in FAILN.finditer(o):
        if int(m.group(1)) > 0:
            return "FAIL"
    if FAILX.search(o):
        return "FAIL"
    return "PASS" if PASSX.search(o) else "UNPARSED"


def v2(o, fix=False):
    r = v1(o)
    if r == "FAIL":
        return r
    if fix:
        if any(int(m.group(2)) > 0 for m in INFIX.finditer(o)):
            return "FAIL"
        if not DIED.search(o) and any(int(m.group(1)) > 0 for m in RC.finditer(o)):
            return "FAIL"
    elif any(int(m.group(1)) > 0 for m in RC.finditer(o)):
        return "FAIL"
    nodes = [(m.group(1), int(m.group(2))) for m in NODE.finditer(o)]
    if any(k == "fail" and x > 0 for k, x in nodes):
        return "FAIL"
    if r == "PASS":
        return r
    if any(k == "pass" and x > 0 for k, x in nodes):
        return "PASS"
    return "UNPARSED"


def decode(content):
    try:
        j = json.loads(content)
    except Exception:
        try:
            j, _ = json.JSONDecoder().raw_decode((content or "").lstrip())
        except Exception:
            return content or ""
    return (j.get("output") or "") if isinstance(j, dict) else (content or "")


half = lambda s: int(hashlib.md5(s.encode()).hexdigest(), 16) % 2
calls = {}
for sid, mid, ts, tc in db.execute("select session_id, id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null"):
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
        if RX.search(cmd):
            calls[(sid, c.get("id"))] = (cmd, ts)
B = []
for sid, mid, cid, content in db.execute("select session_id, id, tool_call_id, content from messages where role='tool' and tool_name='terminal'"):
    k = (sid, cid)
    if k not in calls or not ANCH.match(head(calls[k][0])):
        continue
    o = decode(content)
    B.append(dict(sid=sid, ts=calls[k][1], mid=mid, cmd=calls[k][0], h=head(calls[k][0]), o=o, l2=v2(o), l3=v2(o, True)))
flips = [r for r in B if r["l2"] != r["l3"]]
sess = collections.defaultdict(list)
for r in sorted(B, key=lambda r: (r["ts"], r["mid"])):
    sess[r["sid"]].append(r)


def analyse(sids):
    red = unl = greens = same = lo = hi = first_green = 0
    gaps = []
    cl = collections.Counter()
    for s in sids:
        L = sess[s]
        labs = [r["l3"] for r in L]
        lab = [i for i, x in enumerate(labs) if x != "UNPARSED"]
        if not lab:
            unl += 1
            continue
        i0 = lab[0]
        if labs[i0] == "PASS":
            first_green += 1
            continue
        if i0 > 0:
            continue  # UNPARSED before first label: indeterminate, excluded
        red += 1
        t = L[0]["h"].split()
        cl[" ".join(t[:3])] += 1
        pj = next((j for j in range(1, len(L)) if labs[j] == "PASS"), None)
        if pj is not None:
            greens += 1
            gaps.append(pj)
            same += (L[pj]["h"] == L[0]["h"])
            hi += 1
            if not any(labs[j] == "UNPARSED" for j in range(1, pj)):
                lo += 1
        elif any(labs[j] == "UNPARSED" for j in range(1, len(L))):
            hi += 1  # upper bound: an unparsed call after the red counts as green
    return dict(sessions=len(sids), unlabeled=unl, first_green=first_green, red_first=red, greens=greens,
                P_green=round(greens / red, 3) if red else None, P_lo=round(lo / red, 3) if red else None, P_hi=round(hi / red, 3) if red else None,
                never_green_share=round(1 - greens / red, 3) if red else None,
                median_calls_fail_to_pass=statistics.median(gaps) if gaps else None,
                same_suite_share=round(same / greens, 3) if greens else None,
                top3_cluster_share=round(sum(v for _, v in cl.most_common(3)) / red, 3) if red else None, top3=cl.most_common(3))


allS = sorted(sess)
out = dict(n_rows=len(B), n_sessions=len(allS), flips_total=len(flips), all=analyse(allS))
for h in (0, 1):
    out["half%d" % h] = analyse([s for s in allS if half(s) == h])
    out["flips_half%d" % h] = sum(half(r["sid"]) == h for r in flips)
random.seed(82)
bs = []
for _ in range(2000):
    a = analyse([random.choice(allS) for _ in allS])
    if a["P_green"] is not None:
        bs.append(a["P_green"])
bs.sort()
out["P_green_ci"] = [bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs))]]
out["flips"] = [dict(was=r["l2"], now=r["l3"], cmd=r["cmd"][:120], tail=r["o"][-300:]) for r in flips]
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r82_out.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "flips"}))
