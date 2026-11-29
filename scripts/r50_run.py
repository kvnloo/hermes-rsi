import sqlite3, collections
import numpy as np
from scipy.stats import spearmanr

rows = []
for p in ['tek', 'poteto', 'pc']:
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    q = ("select id,parent_session_id,source,model,tool_call_count,message_count,api_call_count,"
         "input_tokens,output_tokens,cache_write_tokens,cache_read_tokens,estimated_cost_usd from sessions")
    S = {r[0]: list(r) for r in c.execute(q)}
    for r in S.values():
        for i in range(4, 12):
            r[i] = r[i] or 0
    keep = []
    for r in S.values():
        pa = r[1]
        if pa and pa in S:
            for i in range(4, 12):
                S[pa][i] += r[i]
        else:
            keep.append(r)
    rows += keep
print("rows", len(rows))
A = np.array([[r[4], r[5], r[6], r[7] + r[8] + r[9], r[10], r[11]] for r in rows], float)
src = np.array([r[2] for r in rows])
mod = np.array([r[3] or '' for r in rows])
ok = A[:, 3] > 0
print("used", ok.sum(), "dropped no-token", (~ok).sum())


def ev(m, name):
    a = A[m]
    if len(a) < 30:
        return
    tok = a[:, 3]
    out = [name, len(a)]
    for j, n in ((0, 'tool'), (1, 'msg'), (2, 'api')):
        out.append(f"{n}:rho={spearmanr(a[:, j], tok)[0]:.3f}")
    k = max(1, len(a) // 10)
    t = set(np.argsort(-tok)[:k])
    u = set(np.argsort(-a[:, 0])[:k])
    out.append(f"top10ov={len(t & u) / k:.3f}")
    out.append(f"cacheR_rho={spearmanr(a[:, 0], a[:, 4])[0]:.3f} cost_rho={spearmanr(a[:, 0], a[:, 5])[0]:.3f}")
    print(*out)


ev(ok, 'pooled')
print("--- addenda")
print("cache_read share:", round(A[ok, 4].sum() / (A[ok, 3].sum() + A[ok, 4].sum()), 3))
priced = ok & (A[:, 5] > 0)
print("priced", priced.sum(), "zero-cost among used", (ok & (A[:, 5] == 0)).sum())
ev(priced, 'priced-pooled')
for s, n in collections.Counter(src[priced]).most_common(4):
    ev(priced & (src == s), 'priced src=' + s)
rng = np.random.default_rng(0)
idx = np.where(ok)[0]
d = []
for _ in range(300):
    b = rng.choice(idx, len(idx))
    d.append(spearmanr(A[b, 0], A[b, 3])[0] - spearmanr(A[b, 1], A[b, 3])[0])
print("boot rho_tool-rho_msg CI", np.percentile(d, [2.5, 97.5]).round(4))
print("--- strata")
for s, n in collections.Counter(src[ok]).most_common(6):
    ev(ok & (src == s), 'src=' + s)
for s, n in collections.Counter(mod[ok]).most_common(4):
    ev(ok & (mod == s), 'model=' + s)
