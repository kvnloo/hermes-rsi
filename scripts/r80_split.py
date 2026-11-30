"""r80 PREREG (committed before any number). Read-only tek state.db, descriptive, outside harness.json.
H: enough of r79's UNPARSED anchored test rows are format-unrecognized (not pipe-cut, not died) that a parser v2 could lift
parse coverage to >=0.70. Denominator = r79 B rows (834), coverage 0.619. Need parsed >= ceil(0.70*n), so recoverable
UNPARSED needed R = ceil(0.70*n) - (PASS+FAIL), computed in script (expected ~68).
Exhaustive ordered buckets over UNPARSED rows (first match wins):
 DIED: output matches Traceback|ModuleNotFoundError|command not found|ERROR collecting|No such file|timed out|no tests ran|Permission denied
 UNREC: output matches loose summary hint: pass(ed|es)? | fail(ed|ures?|s)? | check/cross marks | 'ok <digit>' | 'Tests:' | 'Test Files'
 PIPE: head-stripped command contains a pipe (summary may be cut)
 OTHER: rest (incl. empty output)
Bars: KEEP parser-v2 line iff UNREC >= R AND hand-check of 30 random UNREC rows (seed 80, +-150 chars around the hint) shows
>= 20 contain a real recognizable test summary line. Else CLOSE the parsed-label line (no parser v2). DIED/PIPE are only
counted; no label class is defined from them. Consumer limit: tek only; nothing here joins the harness.json split (r78);
a route to a model metric needs a refreshed extract that includes tek (r81+ in either branch)."""
import sqlite3, json, re, random, collections, math

OUT = "/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r80_out.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
PRE = re.compile(r"^(cd\s+\S+\s*(&&|;)\s*|[A-Za-z_][A-Za-z0-9_]*=\S*\s+|timeout\s+\d+\s+|uv run\s+|(\S*/)?(\.venv|venv)/bin/|(\S*/)?python3?\s+-m\s+)")
ANCH = re.compile(r"^(\S*/)?(pytest|unittest|vitest|jest)\b|^(npm|yarn|pnpm)\s+(run\s+)?test\b|^go test\b|^cargo test\b|^make test\b|^npx\s+(vitest|jest)\b")
FAILN = re.compile(r"\b(\d+) (failed|errors?)\b")
FAILX = re.compile(r"FAILED|FAIL\t|test result: FAILED")
PASSX = re.compile(r"\b\d+ passed\b|^OK\s*$|^ok\s|test result: ok", re.M)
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


def parse(o):
    for m in FAILN.finditer(o):
        if int(m.group(1)) > 0:
            return "FAIL"
    if FAILX.search(o):
        return "FAIL"
    return "PASS" if PASSX.search(o) else "UNPARSED"


def bucket(r):
    if DIED.search(r["full"]):
        return "DIED"
    if HINT.search(r["full"]):
        return "UNREC"
    if "|" in head(r["cmd"]):
        return "PIPE"
    return "OTHER"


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
            calls[(sid, c.get("id"))] = cmd
B = []
for sid, cid, content in db.execute("select session_id, tool_call_id, content from messages where role='tool' and tool_name='terminal'"):
    cmd = calls.get((sid, cid))
    if cmd is None or not ANCH.match(head(cmd)):
        continue
    try:
        o = json.loads(content).get("output") or ""
    except Exception:
        o = content or ""
    B.append(dict(cmd=cmd, full=o, lab=parse(o)))
cnt = collections.Counter(r["lab"] for r in B)
n = len(B)
R = math.ceil(0.70 * n) - (cnt["PASS"] + cnt["FAIL"])
U = [r for r in B if r["lab"] == "UNPARSED"]
for r in U:
    r["b"] = bucket(r)
bc = collections.Counter(r["b"] for r in U)
random.seed(80)
un = [r for r in U if r["b"] == "UNREC"]
hc = random.sample(un, min(30, len(un)))


def ctx(r):
    m = HINT.search(r["full"])
    return r["full"][max(0, m.start() - 150):m.end() + 150]


out = dict(n=n, counts=dict(cnt), R_needed=R, buckets=dict(bc), handcheck=[dict(cmd=r["cmd"][:100], ctx=ctx(r)) for r in hc])
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "handcheck"}))
