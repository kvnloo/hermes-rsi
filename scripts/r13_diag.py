"""r13 diagnostic (post hoc, descriptive only): why zero duplicate groups with a timeout."""
import runpy, sys, collections
sys.argv = ["x", "/dev/null"]
g = runpy.run_path("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r13_dup.py")
rows = g["rows"]
for name, rs in (("all", rows),):
    ex = collections.defaultdict(set); exd = collections.defaultdict(set)
    for s, d, n, sh, sid, ts, to in rs:
        ex[(s, d, n)].add(sid); exd[n].add(sid)
    print("calls", len(rs), "distinct norm cmds", len(exd), "groups>=2 sessions same day", sum(len(v) >= 2 for v in ex.values()), "any-day", sum(len(v) >= 2 for v in exd.values()))
    to = [r for r in rs if r[6]]
    print("timeouts", len(to), "distinct timeout cmds", len({r[2] for r in to}))
    print("timeouts whose norm cmd appears in >=2 sessions any day:", sum(len(exd[r[2]]) >= 2 for r in to))
    print("same-session repeat of identical cmd among timeouts:", sum(1 for r in to if sum(1 for q in rs if q[4]==r[4] and q[2]==r[2])>1))
    print("share calls whose cmd is in >=2 sessions", sum(len(exd[r[2]]) >= 2 for r in rs) / len(rs))
