"""r80 PREREG (committed before any number is printed). Read-only tek state.db, descriptive, OBSERVATIONAL (models not
randomly assigned; no routing claim even on pass; goal 3 unmeasured). Outside harness.json.
Regexes copied from velocity r79_parse.py (commit 88ab208); writes only to this worktree.
H: feasibility gate for 'tokens to first green, Opus vs Sonnet'. Unit = tek session whose sessions.model maps to one family.
Anchored test calls = velocity denominator B (RX match, then head() startswith runner). Label PASS/FAIL/UNPARSED by velocity parse().
Determinate-first-green session: first PARSED-PASS anchored call exists and no UNPARSED anchored call precedes it.
Bar: >=30 determinate sessions in BOTH opus and sonnet families -> r81 may run the comparison; else thread retired on size.
Secondary (no bar): UNPARSED rate by family (calls); sessions with null model excluded and counted; token granularity:
share of messages up to first-green with token_count>0, and whether sessions.* tokens are session totals only."""
import sqlite3, json, re, collections

OUT = "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r80_out.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
PRE = re.compile(r"^(cd\s+\S+\s*(&&|;)\s*|[A-Za-z_][A-Za-z0-9_]*=\S*\s+|timeout\s+\d+\s+|uv run\s+|(\S*/)?(\.venv|venv)/bin/|(\S*/)?python3?\s+-m\s+)")
ANCH = re.compile(r"^(\S*/)?(pytest|unittest|vitest|jest)\b|^(npm|yarn|pnpm)\s+(run\s+)?test\b|^go test\b|^cargo test\b|^make test\b|^npx\s+(vitest|jest)\b")
FAILN = re.compile(r"\b(\d+) (failed|errors?)\b")
FAILX = re.compile(r"FAILED|FAIL\t|test result: FAILED")
PASSX = re.compile(r"\b\d+ passed\b|^OK\s*$|^ok\s|test result: ok", re.M)


def head(cmd):
    c = cmd.strip()
    while True:
        m = PRE.match(c)
        if not m or m.end() == 0:
            break
        c = c[m.end():]
    return c


def parse(out):
    for m in FAILN.finditer(out):
        if int(m.group(1)) > 0:
            return "FAIL"
    if FAILX.search(out):
        return "FAIL"
    if PASSX.search(out):
        return "PASS"
    return "UNPARSED"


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
for sid, cid, content, ts in db.execute("select session_id,tool_call_id,content,timestamp from messages where role='tool' and tool_name='terminal'"):
    if (sid, cid) not in calls:
        continue
    try:
        o = json.loads(content).get("output") or ""
    except Exception:
        o = content or ""
    rows.append((sid, ts, parse(o)))
smodel = dict(db.execute("select id, model from sessions"))
bys = collections.defaultdict(list)
for sid, ts, lab in sorted(rows, key=lambda r: r[1]):
    bys[sid].append((ts, lab))
out = {"anchored_calls": len(rows), "sessions": len(bys)}
res = collections.defaultdict(collections.Counter)
for sid, lst in bys.items():
    f = fam(smodel.get(sid))
    if f is None:
        res["NULL"]["sessions"] += 1
        continue
    r = res[f]
    r["sessions"] += 1
    for ts, lab in lst:
        r["calls_" + lab] += 1
    first = None
    for ts, lab in lst:
        if lab == "UNPARSED":
            break
        if lab == "PASS":
            first = ts
            break
    if first is not None:
        r["determinate"] += 1
        n, nz = db.execute("select count(*), sum(token_count>0) from messages where session_id=? and timestamp<=?", (sid, first)).fetchone()
        r["msgs_to_green"] += n
        r["msgs_tok_pos"] += nz or 0
    elif any(l == "PASS" for _, l in lst):
        r["pass_after_unparsed"] += 1
out["by_family"] = {k: dict(v) for k, v in res.items()}
for f, v in out["by_family"].items():
    c = v.get("calls_PASS", 0) + v.get("calls_FAIL", 0) + v.get("calls_UNPARSED", 0)
    v["unparsed_rate"] = round(v.get("calls_UNPARSED", 0) / c, 3) if c else None
    v["tok_pos_share"] = round(v.get("msgs_tok_pos", 0) / v["msgs_to_green"], 3) if v.get("msgs_to_green") else None
d = {f: out["by_family"].get(f, {}).get("determinate", 0) for f in ("opus", "sonnet")}
out["bar"] = {"determinate": d, "pass": all(x >= 30 for x in d.values())}
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
