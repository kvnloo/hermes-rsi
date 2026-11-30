"""r81 PREREG (committed before any number). Read-only tek state.db, descriptive, outside harness.json. Scope: tek proposal only.
H: parser v2 (v1 rules from r79 + node:test 'ℹ pass/fail N' and TAP '# pass/fail N' multi-block, 'rc=N' nonzero => FAIL for
compound commands, JSON raw_decode recovery when json.loads fails) lifts anchored-test-call parse coverage from v1 to >=0.70
on a HELD-OUT half, with low false-verified.
Split: session_id md5 parity; 0 = design half (sanity prints only), 1 = SCORE half. Denominator B = r79 anchored rows.
Ceiling (stated now, computed in script): max coverage = (v1 PASS+FAIL + r80 UNREC) / n, r80 full-data value 653/834 = 0.783.
Bars on SCORE half (all must pass for KEEP): (1) v2 coverage >= 0.70; (2) hand-check of 30 random NEWLY parsed rows (v1 UNPARSED
-> v2 PASS/FAIL; seed 81; rows hand-checked in r80 excluded by cmd+tail match; single rater reads the output tail) has
<= 3 wrong, 'wrong' = label contradicts the output's own summary or a failing block/rc in the same output (false-verified
counted); (3) sessions with >=1 parsed label >= 30, and share of those sessions whose first parsed label is not PASS
>= 0.15 (until-first-PASS non-degenerate).
EXIT: any bar missed => DROP the parsed-label thread, NO parser v3. All pass => r82 measures turns-until-first-green base rate on tek.
Consumer limit: tek post 2026-11-18 only; cannot score the live poteto A/B or join harness.json (r78)."""
import sqlite3, json, re, random, collections, hashlib, sys

MODE = sys.argv[1] if len(sys.argv) > 1 else "design"
OUT = "/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r81_%s.json" % MODE
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
PRE = re.compile(r"^(cd\s+\S+\s*(&&|;)\s*|[A-Za-z_][A-Za-z0-9_]*=\S*\s+|timeout\s+\d+\s+|uv run\s+|(\S*/)?(\.venv|venv)/bin/|(\S*/)?python3?\s+-m\s+)")
ANCH = re.compile(r"^(\S*/)?(pytest|unittest|vitest|jest)\b|^(npm|yarn|pnpm)\s+(run\s+)?test\b|^go test\b|^cargo test\b|^make test\b|^npx\s+(vitest|jest)\b")
FAILN = re.compile(r"\b(\d+) (failed|errors?)\b")
FAILX = re.compile(r"FAILED|FAIL\t|test result: FAILED")
PASSX = re.compile(r"\b\d+ passed\b|^OK\s*$|^ok\s|test result: ok", re.M)
NODE = re.compile(r"(?:ℹ|#)\s*(pass|fail)\s+(\d+)")
RC = re.compile(r"\brc=(\d+)")
DIED = re.compile(r"Traceback|ModuleNotFoundError|command not found|ERROR collecting|No such file|timed out|no tests ran|Permission denied", re.I)
HINT = re.compile(r"\bpass(ed|es)?\b|\bfail(ed|ures?|s)?\b|✓|✗|\bok \d|Tests?:|Test Files", re.I)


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


def v2(o):
    r = v1(o)
    if r == "FAIL":
        return r
    if any(int(m.group(1)) > 0 for m in RC.finditer(o)):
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
            return content or "", True
    if not isinstance(j, dict):
        return content or "", True
    return j.get("output") or "", False


def half(sid):
    return int(hashlib.md5(sid.encode()).hexdigest(), 16) % 2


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
for sid, cid, content in db.execute("select session_id, tool_call_id, content from messages where role='tool' and tool_name='terminal'"):
    k = (sid, cid)
    if k not in calls or not ANCH.match(head(calls[k][0])):
        continue
    o, bad = decode(content)
    B.append(dict(sid=sid, ts=calls[k][1], cmd=calls[k][0], o=o, bad=bad, l1=v1(o), l2=v2(o)))
U = [r for r in B if r["l1"] == "UNPARSED"]
un80 = [r for r in U if not DIED.search(r["o"]) and HINT.search(r["o"])]
random.seed(80)
excl = set((r["cmd"], r["o"][-200:]) for r in random.sample(un80, min(30, len(un80))))
rows = [r for r in B if half(r["sid"]) == (1 if MODE == "score" else 0)]
n = len(rows)


def cov(key):
    return round(sum(r[key] != "UNPARSED" for r in rows) / n, 3) if n else None


new = [r for r in rows if r["l1"] == "UNPARSED" and r["l2"] != "UNPARSED" and (r["cmd"], r["o"][-200:]) not in excl]
random.seed(81)
hc = random.sample(new, min(30, len(new)))
bys = collections.defaultdict(list)
for r in sorted(rows, key=lambda r: r["ts"]):
    if r["l2"] != "UNPARSED":
        bys[r["sid"]].append(r["l2"])
nondeg = sum(1 for v in bys.values() if v[0] != "PASS")
out = dict(mode=MODE, n=n, sessions_rows=len(set(r["sid"] for r in rows)), v1_cov=cov("l1"), v2_cov=cov("l2"),
           v2_counts=dict(collections.Counter(r["l2"] for r in rows)), json_bad=sum(r["bad"] for r in rows),
           ceiling_all=round(sum(1 for r in B if r["l1"] != "UNPARSED" or (not DIED.search(r["o"]) and HINT.search(r["o"]))) / len(B), 3),
           newly_parsed=len([r for r in rows if r["l1"] == "UNPARSED" and r["l2"] != "UNPARSED"]), newly_eligible=len(new),
           sessions_with_label=len(bys), first_not_pass_share=round(nondeg / len(bys), 3) if bys else None,
           excl_n=len(excl),
           handcheck=[dict(lab=r["l2"], cmd=r["cmd"][:140], tail=r["o"][-500:]) for r in hc])
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "handcheck"}))
