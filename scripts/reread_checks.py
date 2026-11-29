"""Round 5 checks: tokenizer density gap, reasoning, dropped-session coverage, bootstrap. Read-only."""
import sqlite3, json, collections, random
import numpy as np

CAP = 8000
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r5_checks.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
t0 = db.execute("select max(started_at) from sessions").fetchone()[0] - 7 * 86400
sess = db.execute(
    "select s.id, s.source, s.api_call_count, coalesce(s.input_tokens,0)+coalesce(s.cache_read_tokens,0)+coalesce(s.cache_write_tokens,0),"
    "s.started_at, coalesce(length(p.prompt),0), coalesce(s.output_tokens,0), coalesce(s.reasoning_tokens,0) from sessions s "
    "left join system_prompts p on p.hash=s.system_prompt_hash where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (t0,)).fetchall()
S = {r[0]: r for r in sess}
msgs = collections.defaultdict(list)
q = ("select m.session_id, m.role, coalesce(length(coalesce(m.api_content,m.content)),0), coalesce(length(m.tool_calls),0), coalesce(m.tool_name,''),"
     "m.active, m.compacted, coalesce(length(m.reasoning),0)+coalesce(length(m.reasoning_content),0)+coalesce(length(m.reasoning_details),0) "
     "from messages m join sessions s on s.id=m.session_id where s.started_at>=? and s.model='claude-opus-5-5' order by m.session_id, m.id")
for r in db.execute(q, (t0,)):
    msgs[r[0]].append(r[1:])

used, dropped = {}, collections.defaultdict(lambda: [0, 0])
out_rows = []
for sid, r in S.items():
    ms = msgs.get(sid, [])
    n = sum(1 for m in ms if m[0] == "assistant")
    if not ms or any(m[4] == 0 or m[5] == 1 for m in ms) or abs(n - r[2]) > 0.2 * r[2]:
        dropped[r[1]][0] += 1
        dropped[r[1]][1] += r[3]
        continue
    k = 0
    pend = []
    cap_saved = chars = 0
    first = True
    chars_r = 0  # reasoning chars total (not re-read in ledger; output side)
    asst_chars = 0
    for role, clen, tclen, tool, act, comp, rlen in ms:
        if role == "assistant":
            k += 1
            for kind, sz in pend:
                chars += sz * (n - k + 1)
                if kind == "tool":
                    cap_saved += max(sz - CAP, 0) * (n - k + 1)
            pend = []
            chars += (clen + tclen) * (n - k)
            asst_chars += clen + tclen
            chars_r += rlen
        elif role == "tool":
            pend.append(("tool", clen))
        else:
            pend.append(("user", clen))
    chars += r[5] * n
    used[sid] = dict(src=r[1], start=r[4], actual=r[3], n=n, chars=chars, saved=cap_saved, out_tok=r[6], rea_tok=r[7],
                     asst_chars=asst_chars, rea_chars=chars_r)

res = {"dropped": {s: {"n": v[0], "input_side_tokens": v[1]} for s, v in dropped.items()}}
tot_all = sum(r[3] for r in sess)
res["dropped_token_share_of_all"] = sum(v[1] for v in dropped.values()) / tot_all
res["dropped_token_share_by_source_of_source"] = {
    s: dropped[s][1] / sum(r[3] for r in sess if r[1] == s) for s in dropped}
U = list(used.values())
# output-side density, independent of the reconstruction
ot = sum(u["out_tok"] for u in U)
res["output_density"] = dict(
    asst_chars_per_out_tok=sum(u["asst_chars"] for u in U) / ot,
    asst_plus_reasoning_chars_per_out_tok=sum(u["asst_chars"] + u["rea_chars"] for u in U) / ot,
    reasoning_chars=sum(u["rea_chars"] for u in U), reasoning_tokens=sum(u["rea_tok"] for u in U), out_tok=ot)
# density by session length
bk = collections.defaultdict(list)
for u in U:
    b = "1-2" if u["n"] <= 2 else "3-10" if u["n"] <= 10 else "11-50" if u["n"] <= 50 else "50+"
    bk[b].append(u["chars"] / u["actual"])
res["chars_per_actual_token_by_calls"] = {b: dict(n=len(v), median=float(np.median(v))) for b, v in bk.items()}
# bracket: what share would be if the gap is missing content rather than density
cpt_recon = float(np.median([u["chars"] / u["actual"] for u in U if u["start"] < np.median([x["start"] for x in U])]))
res["chars_per_token_recon_early"] = cpt_recon
# bootstrap on late half over sessions
med = float(np.median([u["start"] for u in U]))
late = [u for u in U if u["start"] >= med]
share = lambda L: sum(u["saved"] for u in L) / sum(u["chars"] for u in L)
res["late_share"] = share(late)
rng = random.Random(0)
bs = sorted(share([late[rng.randrange(len(late))] for _ in late]) for _ in range(1000))
res["late_share_bootstrap_95"] = [bs[25], bs[974]]
# the same with reconstructed share as share of ACTUAL tokens (assume gap is missing content): saved_tokens / actual
res["low_bracket_saved_over_actual"] = sum(u["saved"] / 3.5 for u in late) / sum(u["actual"] for u in late)
res["low_bracket_saved_over_actual_at_cpt"] = sum(u["saved"] / cpt_recon for u in late) / sum(u["actual"] for u in late)
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
