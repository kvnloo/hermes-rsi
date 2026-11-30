"""r79 follow-up (post hoc, advisor-requested): explicit failing-summary count among exit-0 runner calls, masked vs
unmasked, and a match-window re-dump of masked hand-check rows. Reuses r79_post.py logic via exec; output r79_fix.json."""
src = open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/scripts/r79_post.py").read()
src = src.replace('src.replace("r79_out.json", "r79_post.json")', 'src.replace("r79_out.json", "r79_fix_tmp.json")')
src = src.replace('exec(compile(src, "r79_post_exec", "exec"))', 'ns = {}\nexec(compile(src, "r79_post_exec", "exec"), ns)')
src = src.replace('"/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/scripts/r79_run.py"', '"/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/scripts/r79_run.py"')
exec(compile(src, "r79_fix_pre", "exec"))
import re, json, random
ns["print"] = None
runner, masked, um = ns["runner"], ns["masked"], ns["um"]
# explicit failing summary: nonzero 'N failed', 'FAILED (', 'not ok', 'FAILED:' lines, 'Ran N tests' then FAILED
BAD = re.compile(r"\b[1-9]\d* failed\b|FAILED \(|^not ok\b|^FAILED\b|\bFAIL:|\n\s*FAILED\b", re.M)
def bad(rs):
    return sum(bool(BAD.search(r[4])) for r in rs)
res = {"masked_n": len(masked), "masked_bad": bad(masked), "masked_bad_share": bad(masked) / len(masked),
       "unmasked_n": len(um), "unmasked_bad": bad(um), "unmasked_bad_share": bad(um) / max(1, len(um)),
       "all_runner_bad": bad(masked) + bad(um)}
RXm = ns["RX"]
random.seed(79)
sample = random.sample(masked, 10)
win = []
for r in sample:
    mm = RXm.search(r[2])
    s = max(0, mm.start() - 80)
    win.append(r[2][s:mm.end() + 120].replace("\n", "\\n"))
res["masked_windows"] = win
json.dump(res, open("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r79_fix.json", "w"), indent=1)
import sys
sys.stdout.write(json.dumps(res, indent=1)[:6000] + "\n")
