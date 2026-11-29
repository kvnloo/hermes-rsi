"""r18 post hoc: discriminate TTL 300 vs 3600 via excess residual by gap class; chars/token sensitivity."""
import sqlite3, json
import numpy as np
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = db.execute("select id,started_at,cache_write_tokens from sessions where source='cron' and model='claude-opus-5-5' and started_at>=1795336911.9 and api_call_count>0").fetchall()
med = np.median([s[1] for s in S]); late = [s for s in S if s[1] >= med]
M = {}
for sid, st, cw in late:
    ms = db.execute("select role,coalesce(length(content),0)+coalesce(length(tool_calls),0),timestamp from messages where session_id=? order by timestamp,id", (sid,)).fetchall()
    M[sid] = ms
def feats(CH):
    R = []
    for sid, st, cw in late:
        pref = 0.0; app = 0.0; first = True; lastA = None; mid = 0.0; lng = 0.0; nm = nl = 0
        for role, ln, ts in M[sid]:
            t = ln / CH
            if role == "assistant":
                if lastA is not None:
                    g = ts - lastA
                    if g > 3600: lng += pref; nl += 1
                    elif g > 300: mid += pref; nm += 1
                lastA = ts
                if not first: app += t
                first = False
            elif not first: app += t
            pref += t
        R.append((cw, app, mid, lng, nm, nl))
    return np.array(R, float)
out = {}
rng = np.random.default_rng(0)
for CH in (3.0, 3.5, 4.0):
    A = feats(CH); cw, app, mid, lng, nm, nl = A.T
    base = (nm == 0) & (nl == 0)
    C0 = np.median(cw[base] - app[base])
    ex = cw - app - C0
    X = np.c_[mid + C0 * nm, lng + C0 * nl]
    def fit(idx):
        return np.linalg.lstsq(X[idx], ex[idx], rcond=None)[0]
    idx = np.arange(len(cw)); b = fit(idx)
    bs = np.array([fit(rng.choice(idx, len(idx))) for _ in range(500)])
    out[str(CH)] = dict(C0=float(C0), n_base=int(base.sum()), n_mid_only=int(((nm > 0) & (nl == 0)).sum()), n_long=int((nl > 0).sum()),
                        slope_mid=float(b[0]), ci_mid=np.percentile(bs[:, 0], [2.5, 97.5]).tolist(),
                        slope_long=float(b[1]), ci_long=np.percentile(bs[:, 1], [2.5, 97.5]).tolist(),
                        adj_share=float((b[0]*(mid+C0*nm).sum()+b[1]*(lng+C0*nl).sum())/cw.sum()),
                        adj_share_ci=np.percentile([(x[0]*(mid+C0*nm).sum()+x[1]*(lng+C0*nl).sum())/cw.sum() for x in bs],[2.5,97.5]).tolist(),
                        ttl300_share=float((mid + lng + C0 * (nm + nl)).sum() / cw.sum()),
                        ttl3600_share=float((lng + C0 * nl).sum() / cw.sum()),
                        base_resid_q=np.percentile(cw[base] - app[base], [10, 25, 50, 75, 90]).tolist())
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r18_post.json", "w"), indent=1)
