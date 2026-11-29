"""Round 20: fixed-prefix share of cache_read in long tek Opus gui+subagent sessions. usage: r20_prefix.py [late]
Fit on early half only; late evaluated only when arg 'late' given (after prereg commit)."""
import sqlite3, sys
import numpy as np

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute(
    "select id,source,started_at,input_tokens,cache_read_tokens,cache_write_tokens,api_call_count from sessions "
    "where model='claude-opus-5-5' and api_call_count>0").fetchall()
med = np.median([r[2] for r in rows])
PR = dict(inp=4.0, cr=0.2, cw=8.0, out=20.0)

def feats(sid, n):
    ms = db.execute("select role,coalesce(length(content),0)+coalesce(length(tool_calls),0) from messages "
                    "where session_id=? and compacted=0 order by timestamp,id", (sid,)).fetchall()
    cum = 0; S = 0; calls = 0
    for role, L in ms:
        if role == "assistant":
            S += cum; calls += 1
        cum += L
    # scale to api_call_count if message-derived calls differ
    return S, calls

def build(sel):
    X = []; y = []; meta = []
    for sid, src, t, i, cr, cw, n in sel:
        S, calls = feats(sid, n)
        X.append([n, S]); y.append(i + cr + cw); meta.append((src, n, cr, calls))
    return np.array(X, float), np.array(y, float), meta

late_flag = len(sys.argv) > 1 and sys.argv[1] == "late"
for grp in ["gui", "subagent"]:
    early = [r for r in rows if r[1] == grp and r[2] < med and r[6] > 40]
    Xe, ye, me = build(early)
    coef = np.linalg.lstsq(Xe, ye, rcond=None)[0]
    pe = Xe @ coef
    print(grp, "EARLY n", len(early), "P=%.0f tok  1/c=%.4f tok/char" % tuple(coef),
          "agg err %.3f" % ((pe.sum() - ye.sum()) / ye.sum()),
          "median |rel| %.3f" % np.median(np.abs(pe - ye) / ye))
    if not late_flag:
        continue
    lt = [r for r in rows if r[1] == grp and r[2] >= med and r[6] > 40]
    Xl, yl, ml = build(lt)
    pl = Xl @ coef
    agg = (pl.sum() - yl.sum()) / yl.sum(); mr = np.median(np.abs(pl - yl) / yl)
    N = Xl[:, 0]; cr = np.array([m[2] for m in ml], float)
    share = (coef[0] * (N - 1)).sum() / cr.sum()
    print(grp, "LATE n", len(lt), "agg err %.3f median|rel| %.3f gate %s" % (agg, mr, abs(agg) <= .15 and mr <= .25),
          "prefix share of cache_read %.3f" % share, "cr_tok %.3gM" % (cr.sum() / 1e6))
    print("   prefix cr $%.0f, bucket cr $%.0f" % ((coef[0] * (N - 1)).sum() * PR["cr"] / 1e6, cr.sum() * PR["cr"] / 1e6))
if late_flag:
    tot = 0
    for r in rows:
        if r[2] >= med:
            tot += (r[3] * PR["inp"] + r[4] * PR["cr"] + r[5] * PR["cw"]) / 1e6
    out = db.execute("select sum(output_tokens) from sessions where model='claude-opus-5-5' and started_at>=? and api_call_count>0", (med,)).fetchone()[0]
    tot += out * PR["out"] / 1e6
    print("late total Opus est cost $%.0f" % tot)
