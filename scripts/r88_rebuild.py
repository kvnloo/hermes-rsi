"""r88: rebuild the velocity ledger. Dry run writes scripts/r88_ledger_rebuilt.md and prints source conflicts;
--apply atomically replaces tracks/velocity/LEDGER.md with it (only if the checker passes and the live file
still equals the committed backup)."""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_check import LAB, ROW, WT, check  # noqa: E402

LIVE = LAB / "tracks/velocity/LEDGER.md"
BACKUP = WT / "scripts/r88_ledger_before.md"
OUT = WT / "scripts/r88_ledger_rebuilt.md"

TAIL = "RECONSTRUCTED in r88 from scripts/r{n}_note.md and rounds/r0{n}/velocity.json; original row lost"
RECON = {
    60: "| 60 | 2026-11-29 (utc; note says real clock about 23:45Z) | The ask-text+length latency ranker beats length alone on poteto, not trained on it (bar gain >=0.05, CI lower>0) | f5fc098 prereg, c6bae00 run, 8902a63 note (" + TAIL.format(n=60) + ") | Spearman len 0.159 -> MiniLM+len 0.220, delta +0.061, session CI -0.022..+0.200 (408 asks, 52 sessions); poteto holdout now used | INCONCLUSIVE (CI bar failed; P12 stays tek-only) | 1 | recall@10% of slow asks on r53 folds, or latency vs an outcome |",
    61: "| 61 | 2026-11-29T23:48Z | Per-ask latency predicts a redirect in the owner's next message (tek) | 647241a prereg, ced9ce6 run, 2cd6fda note (" + TAIL.format(n=61) + ") | within-session len-adjusted Spearman +0.011, CI -0.041..+0.058 (n1715, 185 sessions, 466 redirect events); exact repeats excluded; surrogate unvalidated on tek | INCONCLUSIVE (KEEP failed, DROP missed by 0.008; no goal-3 claim for P12) | 3 | candidate B (undefined) or outcome keeping exact repeats |",
    62: "| 62 | 2026-11-29 (utc) | none run: gate check | 11ddf0b, 27a5f01 notes (" + TAIL.format(n=62) + ") | no metric measured; data.db 167 rows fired 22 (lower bound); tek post-SNAP user msgs 68 in 45 sessions | INCONCLUSIVE (null round) | 1 | wake at post-SNAP bar or fired>22, then new prereg |",
    63: "| 63 | 2026-11-29 (utc; window ends 2026-11-30T00:05Z) | none preregistered: goal-4 approval-timeout lost-hours remeasure (descriptive) | b3c6915, 716e185 (" + TAIL.format(n=63) + ") | tek 39 -> 269 timeouts per 7d (134.8 h); per 1k tool rows 2.15 -> 1.33, no CI; tool rows grew 11x | INCONCLUSIVE (descriptive, bar chosen after numbers) | 4 | wake at >=100 post-SNAP asks over >=10 sessions or fired>22 |",
}


def rows(text):
    return [(int(m.group(1)), s) for s in text.split("\n") if (m := ROW.match(s))]


def show(rev):
    return subprocess.run(["git", "-C", str(WT), "show", rev + ":LEDGER.md"],
                          capture_output=True, text=True, check=True).stdout


before = BACKUP.read_text(encoding="utf-8")
lines = before.split("\n")
heads = [i for i, s in enumerate(lines) if s.startswith("| round |")]
assert len(heads) == 2, heads
block1 = dict(rows("\n".join(lines[:heads[1]])))
block2 = dict(rows("\n".join(lines[heads[1]:])))

early = dict(rows(show("611dba0")))
copy59 = dict(rows((WT / "scripts/r59_ledger_copy.md").read_text()))
# rows 1-59: 611dba0 for 1-58, the r59 copy for 59; report any disagreement with other genuine versions
for rev in ("e810807", "63e65c3", "r59copy", "r41copy"):
    if rev.endswith("copy"):
        other = dict(rows((WT / f"scripts/{rev[:3]}_ledger_copy.md").read_text()))
    else:
        other = dict(rows(show(rev)))
    diff = [n for n, s in other.items() if n <= 58 and early.get(n) != s]
    print(f"rows 1-58 differing, 611dba0 vs {rev}: {diff}")
print("block1 vs block2 differing rounds (64+):", [n for n in block1 if n >= 64 and block1[n] != block2.get(n)])
last_git = dict(rows(show("539a9ba")))
print("539a9ba vs block2 differing rounds (64+):", [n for n in last_git if n >= 64 and last_git[n] != block2.get(n)])

new = {n: early[n] for n in range(1, 59)}
new[59] = copy59[59]
new.update(RECON)
new.update({n: block2[n] for n in range(64, 88)})
OUT.write_text("\n".join(lines[heads[0]:heads[0] + 2] + [new[n] for n in range(1, 88)]) + "\n", encoding="utf-8")

res = check(OUT)
print("rebuilt:", res)
genuine = lambda path: len({n for n, s in rows(path.read_text()) if n not in res["reconstructed"] or "RECONSTRUCTED" not in s})
print("before:", check(BACKUP))
assert all(dict(rows(OUT.read_text()))[n] == block2[n] for n in range(64, 88))
if "--apply" in sys.argv:
    assert res["ok"], "checker failed"
    assert LIVE.read_text(encoding="utf-8") == before, "live ledger changed since backup"
    tmp = LIVE.with_name("LEDGER.md.r88tmp")
    tmp.write_bytes(OUT.read_bytes())
    os.replace(tmp, LIVE)
    print("applied")
