"""r79 PREREG (committed before any number is printed). Read-only tek state.db, descriptive, outside harness.json.
H: a label parsed from the test summary text in the tool result is non-degenerate where exit_code is not
(tokenomics r78: exit_code==0 on 682/689 test calls = 99%).
Denominator A = tokenomics r78 regex over terminal commands (reused unchanged, 4092 calls).
Denominator B (anchored) = A calls whose command, after stripping leading 'cd X &&', env assignments, 'timeout N',
'uv run', venv/bin paths, 'python3 -m', STARTS with a runner (pytest|unittest|vitest|jest|npm/yarn/pnpm [run] test|
go test|cargo test|make test|npx vitest/jest). B excludes cleanup/grep commands that merely mention a runner.
Parse (tool result JSON 'output' field): FAIL if '(\\d+) (failed|errors?)' with n>0, or 'FAILED' / 'FAIL\\t' /
'test result: FAILED' / unittest 'FAILED (' ; PASS if '\\d+ passed', unittest 'OK$', go '^ok\\s', 'test result: ok';
FAIL wins over PASS. Else UNPARSED.
Bars (set now): on B, parse coverage (PASS or FAIL) >= 70%; parsed-FAIL share of parsed >= 15%;
hand-check of 30 random parsed rows against the last 400 chars of output: wrong <= 3 (10%).
KEEP only if all pass; DROP if coverage <70% or fail share <15% (tail-pipes truncate summary).
Post hoc only: per session, test calls until first parsed PASS (turns-until-verified distribution).
Consumer limit: tek-only; poteto has 46 test calls so this cannot score the live A/B."""
import sqlite3, json, re, random, collections

OUT = "/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r79_out.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
PRE = re.compile(r"^(cd\s+\S+\s*(&&|;)\s*|[A-Za-z_][A-Za-z0-9_]*=\S*\s+|timeout\s+\d+\s+|uv run\s+|(\S*/)?(\.venv|venv)/bin/|(\S*/)?python3?\s+-m\s+)")
ANCH = re.compile(r"^(\S*/)?(pytest|unittest|vitest|jest)\b|^(npm|yarn|pnpm)\s+(run\s+)?test\b|^go test\b|^cargo test\b|^make test\b|^npx\s+(vitest|jest)\b")


def head(cmd):
    c = cmd.strip()
    while True:
        m = PRE.match(c)
        if not m or m.end() == 0:
            break
        c = c[m.end():]
    return c


FAILN = re.compile(r"\b(\d+) (failed|errors?)\b")
FAILX = re.compile(r"FAILED|FAIL\t|test result: FAILED")
PASSX = re.compile(r"\b\d+ passed\b|^OK\s*$|^ok\s|test result: ok", re.M)


def parse(out):
    for m in FAILN.finditer(out):
        if int(m.group(1)) > 0:
            return "FAIL"
    if FAILX.search(out):
        return "FAIL"
    if PASSX.search(out):
        return "PASS"
    return "UNPARSED"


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
rows = []
for sid, cid, content in db.execute("select session_id, tool_call_id, content from messages where role='tool' and tool_name='terminal'"):
    k = (sid, cid)
    if k not in calls:
        continue
    cmd, ts = calls[k]
    try:
        j = json.loads(content)
        o = j.get("output") or ""
        ec = j.get("exit_code")
    except Exception:
        o, ec = content or "", None
    rows.append(dict(sid=sid, ts=ts, cmd=cmd, anch=bool(ANCH.match(head(cmd))), ec=ec, lab=parse(o), pipe_hint="NOT of the command before the pipe" in (content or ""), tail=o[-400:]))
B = [r for r in rows if r["anch"]]


def summ(rs):
    n = len(rs)
    c = collections.Counter(r["lab"] for r in rs)
    parsed = c["PASS"] + c["FAIL"]
    return dict(n=n, PASS=c["PASS"], FAIL=c["FAIL"], UNPARSED=c["UNPARSED"], coverage=round(parsed / n, 3) if n else None,
                fail_share_of_parsed=round(c["FAIL"] / parsed, 3) if parsed else None,
                exit0=sum(1 for r in rs if r["ec"] == 0), exit_nonnull=sum(1 for r in rs if r["ec"] is not None),
                pipe_hint=sum(r["pipe_hint"] for r in rs),
                sessions=len({r["sid"] for r in rs}))


out = {"A": summ(rows), "B": summ(B)}
random.seed(79)
parsed = [r for r in B if r["lab"] != "UNPARSED"]
hc = random.sample(parsed, min(30, len(parsed)))
out["handcheck"] = [dict(lab=r["lab"], cmd=r["cmd"][:120], tail=r["tail"][-300:]) for r in hc]
# post hoc: calls until first parsed PASS per session
bys = collections.defaultdict(list)
for r in sorted(B, key=lambda r: r["ts"]):
    bys[r["sid"]].append(r)
until = []
for sid, rs in bys.items():
    for i, r in enumerate(rs, 1):
        if r["lab"] == "PASS":
            until.append(i)
            break
    else:
        until.append(None)
got = sorted(x for x in until if x)
out["posthoc_until_first_pass"] = dict(sessions=len(until), never_pass=until.count(None),
                                       median=got[len(got) // 2] if got else None, dist=dict(collections.Counter(min(x, 6) for x in got)))
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "handcheck"}, indent=1))
