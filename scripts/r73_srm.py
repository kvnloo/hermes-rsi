# r73 prereg: sample-ratio check of live A/B at the assignment unit (session). H0: P(control)=0.5.
# Unit = distinct session_id (arm_of hashes session_id). Exact two-sided binomial + Wilson 95% CI.
# Diagnostic: first vs second half by time.
import sqlite3, json
from scipy.stats import binomtest
c = sqlite3.connect('file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?immutable=1', uri=True)
rows = c.execute('select session_id,arm,min(ts) from decisions group by session_id,arm').fetchall()
def test(rs):
    k = sum(1 for r in rs if r[1] == 'control'); n = len(rs); b = binomtest(k, n, 0.5)
    ci = b.proportion_ci(0.95, method='wilson')
    return dict(n=n, control=k, share=k / n, p=b.pvalue, ci=[ci.low, ci.high])
rs = sorted(rows, key=lambda r: r[2]); h = len(rs) // 2
out = dict(sessions=test(rs), first_half=test(rs[:h]), second_half=test(rs[h:]))
out['rows'] = c.execute('select arm,count(*) from decisions group by arm').fetchall()
print(json.dumps(out, indent=1))
json.dump(out, open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r73_out.json', 'w'), indent=1)
