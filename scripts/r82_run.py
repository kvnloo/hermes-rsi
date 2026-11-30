"""r82 PREREG (committed before any number is printed). Read-only tek state.db, descriptive, OBSERVATIONAL, outside harness.json.
H: parser v2 (velocity r81_parse2.py v1/v2 functions, pinned dba6e9a, copied unedited; its rc-rule and e2e-infix defects are KNOWN
caveats, not fixed here: 1 real false-verified and 2 non-test rc=1 labelled FAIL in its hand-check) lifts determinate-first-green
sessions (r80 definition: first PARSED PASS, no UNPARSED anchored call before it) to >=30 in opus AND sonnet.
Arithmetic stated now: r80 had only 23 sonnet sessions with any anchored call, so sonnet >=30 is IMPOSSIBLE by size unless the
session population grows; the sonnet bar is expected to FAIL on size alone.
Changed-bar fallback (NOT an r80 rerun, labelled so): opus AND at least one other family (gpt, fable, sonnet) >=30 determinate.
Reported: v1 -> v2 determinate per family (all sessions), never-green (no PASS parsed) and unlabeled (no parsed call) sessions
counted separately, not dropped. No turns-to-first-green and no cost comparison this round (velocity r82 / next round).
Cost note for next round: messages.token_count is NULL everywhere; any cost comparison is session-total only and confounded
(models not randomly assigned)."""
import sqlite3, json, re, collections
OUT = "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r82_out.json"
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



def fam(m):
    m = (m or "").lower()
    for k in ("opus", "sonnet", "fable", "haiku", "gpt"):
        if k in m:
            return k
    return ("other:" + m[:20]) if m else None


calls = {}
for sid, mid, ts, tc in db.execute("select session_id,id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null"):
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
            calls[(sid, c.get("id"))] = (cmd, ts)
rows = []
for sid, cid, content in db.execute("select session_id,tool_call_id,content from messages where role='tool' and tool_name='terminal'"):
    k = (sid, cid)
    if k not in calls:
        continue
    o, bad = decode(content)
    rows.append((sid, calls[k][1], v1(o), v2(o)))
smodel = dict(db.execute("select id, model from sessions"))
bys = collections.defaultdict(list)
for sid, ts, a, b in sorted(rows, key=lambda r: r[1]):
    bys[sid].append((a, b))


def det(lst, i):
    for x in lst:
        if x[i] == "UNPARSED":
            return False
        if x[i] == "PASS":
            return True
    return False


res = collections.defaultdict(collections.Counter)
for sid, lst in bys.items():
    f = fam(smodel.get(sid)) or "NULL"
    r = res[f]
    r["sessions"] += 1
    r["det_v1"] += det(lst, 0)
    r["det_v2"] += det(lst, 1)
    r["never_green_v2"] += not any(x[1] == "PASS" for x in lst) and any(x[1] != "UNPARSED" for x in lst)
    r["unlabeled_v2"] += all(x[1] == "UNPARSED" for x in lst)
out = {"anchored_calls": len(rows), "sessions": len(bys), "by_family": {k: dict(v) for k, v in res.items()}}
d = {f: res[f]["det_v2"] for f in ("opus", "sonnet", "gpt", "fable")}
out["bar_r80_letter"] = {"opus": d["opus"], "sonnet": d["sonnet"], "pass": d["opus"] >= 30 and d["sonnet"] >= 30}
out["bar_changed_fallback"] = {"pass": d["opus"] >= 30 and any(d[f] >= 30 for f in ("sonnet", "gpt", "fable")), "det_v2": d}
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
