"""r78 PREREG (committed before run). Read-only tek state.db.
H: sessions with >=1 test-cmd terminal call whose tool result carries exit_code also carry model + token/cost
fields, enough for a 'tokens per verified session' denominator.
Test cmd regex on terminal command (assistant tool_calls JSON): pytest|npm (run )?test|yarn test|pnpm test|go test|
cargo test|make test|unittest|vitest|jest. Join: tool message tool_call_id == call id. Verified = exit_code==0.
Family = opus/sonnet/haiku/fable/other by lowercase substring of sessions.model.
Bar (feasible): >=2 families each with >=30 sessions having test-cmd+exit_code AND total tokens>0.
Coverage/feasibility only; no routing/savings claim (model choice confounded with task difficulty)."""
import sqlite3, json, re, collections

OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r78_out.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
RX = re.compile(r"\b(pytest|npm (run )?test|yarn test|pnpm test|go test|cargo test|make test|unittest|vitest|jest)\b")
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
sess = collections.defaultdict(lambda: [0, 0])
for sid, cid, content in db.execute("select session_id, tool_call_id, content from messages where role='tool' and tool_name='terminal' and content like '%exit_code%'"):
    if (sid, cid) not in calls:
        continue
    try:
        ec = json.loads(content).get("exit_code")
    except Exception:
        continue
    if ec is None:
        continue
    sess[sid][0] += 1
    sess[sid][1] += (ec == 0)
meta = {r[0]: r[1:] for r in db.execute("select id, model, source, coalesce(input_tokens,0)+coalesce(output_tokens,0)+coalesce(cache_read_tokens,0)+coalesce(cache_write_tokens,0), coalesce(actual_cost_usd, estimated_cost_usd) from sessions")}


def fam(m):
    m = (m or "").lower()
    for k in ("opus", "sonnet", "haiku", "fable"):
        if k in m:
            return k
    return "other:" + (m[:20] or "none")


out = {"test_calls": len(calls), "sessions_with_exit": len(sess), "per_family": {}}
for sid, (n, v) in sess.items():
    m, src, tok, cost = meta.get(sid, (None, None, 0, None))
    d = out["per_family"].setdefault(fam(m), {"sessions": 0, "tok_gt0": 0, "cost_nonnull": 0, "verified_sessions": 0, "tok_sum_verified": 0})
    d["sessions"] += 1
    d["tok_gt0"] += tok > 0
    d["cost_nonnull"] += cost is not None
    if v:
        d["verified_sessions"] += 1
        d["tok_sum_verified"] += tok
ok = [k for k, d in out["per_family"].items() if d["tok_gt0"] >= 30]
out["families_meeting_30"] = ok
out["bar_pass"] = len(ok) >= 2
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
