"""Round 18: TTL-rewrite vs cold-start vs growth decomposition of cron Opus cache_write. See notes/r18_prereg.md"""
import sqlite3, json
import numpy as np
from scipy.stats import spearmanr

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = db.execute("select id,started_at,ended_at,cache_write_tokens,cache_read_tokens,api_call_count,title,system_prompt_hash,"
               "length(coalesce(system_prompt,'')) from sessions where source='cron' and model='claude-opus-5-5' "
               "and started_at>=1795336911.9 and api_call_count>0").fetchall()
med = np.median([s[1] for s in S])
late = [s for s in S if s[1] >= med]
CH = 3.5
rows = []
for sid, st, en, cw, cr, calls, title, h, spl in late:
    ms = db.execute("select role,coalesce(length(content),0)+coalesce(length(tool_calls),0),timestamp from messages "
                    "where session_id=? order by timestamp,id", (sid,)).fetchall()
    pref = spl / CH  # tokens in prefix before first call (without tools const)
    first = True
    appended = 0.0
    ttl = {300: 0.0, 3600: 0.0}
    nrew = {300: 0, 3600: 0}
    lastA = None
    for role, ln, ts in ms:
        t = ln / CH
        if role == "assistant":
            if lastA is not None:
                gap = ts - lastA
                for T in ttl:
                    if gap > T:
                        ttl[T] += pref; nrew[T] += 1
            lastA = ts
            if first:
                first = False
            else:
                appended += t
            pref += t
        else:
            if not first:
                appended += t
            pref += t
    rows.append(dict(sid=sid, st=st, en=en, cw=cw, calls=calls, title=title, h=h, spl=spl / CH, app=appended,
                     ttl300=ttl[300], ttl3600=ttl[3600], n300=nrew[300], n3600=nrew[3600]))
cw = np.array([r["cw"] for r in rows], float)
cold0 = np.array([r["spl"] for r in rows]); app = np.array([r["app"] for r in rows])
t300 = np.array([r["ttl300"] for r in rows]); t3600 = np.array([r["ttl3600"] for r in rows])
n300 = np.array([r["n300"] for r in rows]); n3600 = np.array([r["n3600"] for r in rows])
out = dict(n=len(rows), actual_cw_total=float(cw.sum()), est_system_prompt=float(cold0.sum()), est_appended=float(app.sum()),
           est_ttl300=float(t300.sum()), est_ttl3600=float(t3600.sum()), sessions_with_gap300=int((n300 > 0).sum()),
           sessions_with_gap3600=int((n3600 > 0).sum()), total_gaps300=int(n300.sum()), total_gaps3600=int(n3600.sum()))
# tools constant C0: residual after prompt+appended+ttl, median per session (clipped)
for T, tt, nn in [(300, t300, n300), (3600, t3600, n3600)]:
    resid = cw - cold0 - app - tt
    C0 = float(np.median(resid))
    # tool defs also rewritten at each TTL gap
    recon = cold0 + app + tt + C0 * (1 + nn)
    rho = spearmanr(recon, cw).correlation
    out["T%d" % T] = dict(C0=C0, recon_total=float(recon.sum()), ratio_recon_over_actual=float(recon.sum() / cw.sum()),
                          spearman=float(rho), ttl_share=float((tt + C0 * nn).sum() / cw.sum()),
                          cold_share=float((cold0 + C0).sum() / cw.sum()), growth_share=float(app.sum() / cw.sum()))
    out["T%d" % T]["ttl_share_no_const"] = float(tt.sum() / cw.sum())
# secondary: same-title predecessor spacing
allr = sorted([dict(title=s[6], st=s[1], en=s[2], h=s[7]) for s in S], key=lambda r: r["st"])
last = {}; sp = []
for r in allr:
    p = last.get(r["title"])
    if p and r["st"] >= med and p["en"]:
        sp.append((r["st"] - p["en"], r["h"] == p["h"]))
    last[r["title"]] = r
sp_a = np.array([x[0] for x in sp]); same = np.array([x[1] for x in sp])
out["repeat_runs"] = len(sp)
out["repeat_within300"] = float(((sp_a >= 0) & (sp_a <= 300)).mean()) if len(sp) else None
out["repeat_within3600"] = float(((sp_a >= 0) & (sp_a <= 3600)).mean()) if len(sp) else None
out["repeat_same_hash"] = float(same.mean()) if len(sp) else None
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r18_ttl.json", "w"), indent=1)
