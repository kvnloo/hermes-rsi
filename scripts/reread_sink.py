"""Round 5: re-read ledger. Share of reconstructed input-side token-calls removed by a fixed per-result cap (read-only tek state.db)."""
import sqlite3, json, collections
import numpy as np

CAP = 8000
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r5_reread_sink.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
t0 = db.execute("select max(started_at) from sessions").fetchone()[0] - 7 * 86400
sess = db.execute(
    "select s.id, s.source, s.api_call_count, coalesce(s.input_tokens,0)+coalesce(s.cache_read_tokens,0)+coalesce(s.cache_write_tokens,0),"
    "s.started_at, coalesce(length(p.prompt),0) from sessions s left join system_prompts p on p.hash=s.system_prompt_hash "
    "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (t0,)).fetchall()
S = {r[0]: r for r in sess}
msgs = collections.defaultdict(list)
q = ("select m.session_id, m.role, coalesce(length(coalesce(m.api_content,m.content)),0), coalesce(length(m.tool_calls),0), coalesce(m.tool_name,''),"
     "m.active, m.compacted, m._compressed_summary from messages m join sessions s on s.id=m.session_id "
     "where s.started_at>=? and s.model='claude-opus-5-5' order by m.session_id, m.id")
for r in db.execute(q, (t0,)):
    msgs[r[0]].append(r[1:])


def ledger(sid):
    """Return (n_calls, [(kind, tool, size_chars, n_calls_that_include_item)])."""
    items = msgs[sid]
    n_asst = sum(1 for m in items if m[0] == "assistant")
    k = 0
    pend = []
    rec = []
    first_user = True
    for role, clen, tclen, tool, active, comp, summ in items:
        if role == "assistant":
            k += 1
            for kind, tl, sz in pend:  # items present before call k are read by calls k..N
                rec.append((kind, tl, sz, n_asst - k + 1))
            pend = []
            rec.append(("assistant", "", clen + tclen, n_asst - k))  # read by calls k+1..N
        elif role == "tool":
            pend.append(("tool", tool, clen))
        else:
            pend.append(("user_first" if first_user else "user_later", "", clen))
            first_user = False
    rec.append(("system", "", S[sid][5], n_asst))
    return n_asst, rec


def cost_w(size, reads):
    # first read = cache_write 1.25, later reads = cache_read 0.1 (input price units)
    return size * (1.25 + 0.1 * (reads - 1)) if reads > 0 else 0.0


rows = []
skipped = collections.Counter()
for sid, r in S.items():
    ms = msgs.get(sid, [])
    if not ms:
        skipped["no_msgs"] += 1
        continue
    if any(m[4] == 0 or m[5] == 1 or m[6] == 1 for m in ms):
        skipped["compacted_or_inactive"] += 1
        continue
    n, rec = ledger(sid)
    if abs(n - r[2]) > 0.2 * r[2]:
        skipped["call_count_mismatch"] += 1
        continue
    bykind = collections.Counter()
    bytool = collections.Counter()
    capped_tool = collections.Counter()
    for kind, tl, sz, rd in rec:
        bykind[kind] += sz * rd
        if kind == "tool":
            bytool[tl] += sz * rd
            capped_tool[tl] += max(sz - CAP, 0) * rd
    rows.append(dict(
        src=r[1], start=r[4], actual=r[3], calls=n,
        chars=sum(sz * rd for _, _, sz, rd in rec),
        saved=sum(max(sz - CAP, 0) * rd for kind, _, sz, rd in rec if kind == "tool"),
        c_tot=sum(cost_w(sz, rd) for _, _, sz, rd in rec),
        c_sav=sum(cost_w(max(sz - CAP, 0), rd) for kind, _, sz, rd in rec if kind == "tool"),
        bykind=bykind, bytool=bytool, capped_tool=capped_tool))

med = float(np.median([r["start"] for r in rows]))
early = [r for r in rows if r["start"] < med]
late = [r for r in rows if r["start"] >= med]
cpt = float(np.median([r["chars"] / r["actual"] for r in early if r["actual"] > 0]))
res = dict(n_sessions=len(sess), n_used=len(rows), skipped=dict(skipped), n_early=len(early), n_late=len(late),
           chars_per_token_early=cpt, cap=CAP, groups={})
tot_late = sum(r["actual"] for r in late)
cov = ws = wc = 0.0
for src in sorted({r["src"] for r in rows}):
    L = [r for r in late if r["src"] == src]
    E = [r for r in early if r["src"] == src]
    act = sum(r["actual"] for r in L)
    g = dict(n_early=len(E), n_late=len(L), late_token_frac_of_used=act / tot_late)
    if len(L) >= 20:
        rr = np.array([r["chars"] / cpt / r["actual"] for r in L if r["actual"] > 0])
        g["recon_over_actual_median"] = float(np.median(rr))
        g["recon_over_actual_p10_p90"] = [float(np.percentile(rr, 10)), float(np.percentile(rr, 90))]
        g["measured"] = bool(0.7 <= np.median(rr) <= 1.3)
        ch = sum(r["chars"] for r in L)
        g["cap_share_tokens"] = sum(r["saved"] for r in L) / ch
        g["cap_share_cost"] = sum(r["c_sav"] for r in L) / sum(r["c_tot"] for r in L)
        bk, bt, ct = collections.Counter(), collections.Counter(), collections.Counter()
        for r in L:
            bk.update(r["bykind"])
            bt.update(r["bytool"])
            ct.update(r["capped_tool"])
        g["kind_share"] = {k: round(v / ch, 4) for k, v in bk.items()}
        g["top_tools_share"] = {k: round(v / ch, 4) for k, v in bt.most_common(6)}
        g["top_tools_cap_saving_share"] = {k: round(v / ch, 4) for k, v in ct.most_common(6)}
        if g["measured"]:
            cov += act
            ws += g["cap_share_tokens"] * act
            wc += g["cap_share_cost"] * act
    else:
        g["measured"] = False
    res["groups"][src] = g
res["measured_token_coverage_of_used_late"] = cov / tot_late
res["overall_cap_share_tokens_measured"] = ws / cov if cov else None
res["overall_cap_share_cost_measured"] = wc / cov if cov else None
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
