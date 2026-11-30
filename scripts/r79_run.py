"""r79 PREREG (committed before run). Read-only tek state.db (mode=ro).
H: among tek terminal calls matching r78's test regex whose tool result has exit_code==0, the share whose exit code is
masked (runner followed by a pipe '|', ';', '||' or a later newline-separated command, without pipefail) is >= 0.15.
Segments: strip quoted strings, split on newline ; || && |. Runner segment = first segment that, after optional
prefixes (env=, cd, timeout N, uv run, python -m, npx, sudo, time, source), starts with the test regex, and is not
a grep/echo/cat/rg/sed/git/ls/printf mention.
Masked: a later non-empty segment separated by ; newline || , or by | without 'pipefail' in cmd.
Junk guard: runner-position share of regex-matching exit-0 calls >= 0.5, else INCONCLUSIVE (regex is junk).
Bars on masked share of runner-position exit-0 calls: >=0.15 HIGH (exit-code label unusable; next round parses the
summary line); <=0.05 LOW (exit code trustworthy; next round final-test-exit); between INCONCLUSIVE.
Context (no bar): per-call exit-0 rate; share of exit-0 runner calls whose output has failure text. Hand-check
sample of 20 (10 masked, 10 not) dumped for manual review."""
import sqlite3, json, re, random

OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r79_out.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
PRE = re.compile(r"^\s*((\w+=\S*|sudo|time|timeout\s+\d+\w*|uv run|poetry run|npx|python3?( -m)?|cd\s+\S+|source\s+\S+|export\s+\S+)\s+)*")
MENTION = re.compile(r"\s*(grep|echo|cat|rg|sed|git|ls|printf)\b")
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
        if RX.search(cmd):
            calls[(sid, c.get("id"))] = cmd


def segs(cmd):
    s = re.sub(r"'[^']*'|\"[^\"]*\"", "Q", cmd)
    s = s.replace("||", "\x01").replace("&&", "\x02")
    parts, cur = [], ""
    for ch in s:
        if ch in "\n;|\x01\x02":
            parts.append((cur, ch))
            cur = ""
        else:
            cur += ch
    parts.append((cur, ""))
    return parts  # (segment text, separator following it)


def classify(cmd):
    p = segs(cmd)
    for i, (t, sep) in enumerate(p):
        if MENTION.match(t):
            continue
        if RX.match(PRE.sub("", t, count=1)):
            later = [(t3, s3) for t3, s3 in p[i + 1:] if t3.strip()]
            seps = [p[j][1] for j in range(i, len(p) - 1)]
            # a separator only masks if a non-empty segment follows it
            masked = False
            for j in range(i, len(p) - 1):
                if not any(t3.strip() for t3, _ in p[j + 1:]):
                    break
                s = p[j][1]
                if s in (";", "\n", "\x01") or (s == "|" and "pipefail" not in cmd):
                    masked = True
                    break
            return "runner", masked
    return "mention", None


rows = []
n_ec = 0
for sid, cid, content in db.execute("select session_id, tool_call_id, content from messages where role='tool' and tool_name='terminal' and content like '%exit_code%'"):
    cmd = calls.get((sid, cid))
    if cmd is None:
        continue
    try:
        j = json.loads(content)
    except Exception:
        continue
    ec = j.get("exit_code")
    if ec is None:
        continue
    n_ec += 1
    rows.append((sid, cid, cmd, ec, str(j.get("output", ""))))
exit0 = [r for r in rows if r[3] == 0]
cls = [(r, classify(r[2])) for r in exit0]
runner = [(r, m) for r, (k, m) in cls if k == "runner"]
masked = [r for r, m in runner if m]
um = [r for r, m in runner if not m]
FAIL = re.compile(r"\d+ failed|FAILED|Traceback|Error")


def fshare(rs):
    return sum(bool(FAIL.search(r[4])) for r in rs) / max(1, len(rs))


out = {"test_regex_calls": len(calls), "with_exit_code": n_ec, "exit0": len(exit0), "exit0_rate": len(exit0) / n_ec,
       "runner_position_exit0": len(runner), "runner_share_of_exit0": len(runner) / len(exit0),
       "masked": len(masked), "masked_share": len(masked) / max(1, len(runner)),
       "failtext_share_masked": fshare(masked), "failtext_share_unmasked": fshare(um)}
m = out["masked_share"]
out["verdict"] = "INCONCLUSIVE(junk regex)" if out["runner_share_of_exit0"] < 0.5 else ("HIGH" if m >= 0.15 else "LOW" if m <= 0.05 else "INCONCLUSIVE")
random.seed(79)
out["handcheck"] = [{"masked": True, "cmd": r[2][:300]} for r in random.sample(masked, min(10, len(masked)))] + \
                   [{"masked": False, "cmd": r[2][:300]} for r in random.sample(um, min(10, len(um)))]
out["mention_sample"] = [r[2][:200] for r, (k, _) in random.sample(cls, min(40, len(cls))) if k == "mention"][:8]
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
