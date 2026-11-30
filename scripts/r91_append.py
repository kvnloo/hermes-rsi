"""r91: write the note, append P13/P9 updates and one ledger row (append only). Run once."""
import shutil
import subprocess
import sys
import time
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
TRACK = LAB / "tracks/velocity"
WT = LAB / "wt/velocity"
ledger, prop, note = TRACK / "LEDGER.md", TRACK / "PROPOSALS.md", WT / "notes/r91.md"
check = [sys.executable, "-I", "-B", str(WT / "scripts/ledger_check.py")]
now = time.strftime("%FT%TZ", time.gmtime())

row = (f"| 91 | {now} (date -u at row write; runs 07:10-07:16Z) "
       "| null model round, infra only: an anonymous fetch of all-MiniLM-L6-v2 into a lab HF_HOME loads offline and matches the cached embeddings (prereg d2122fc; OK = dim 384 and min cos >=0.999) "
       "| d2122fc prereg+script, final commit (scripts/r91_*, notes/r91.md, results/r91_*); no model change "
       "| no model metric moved. Offline load FAILED (default path, 07:10:15Z) -> OK (lab path work/velocity/hf_home, 91.6 MB); 200 seeded rows x 3 fields vs emb.npz: min cos 1.0, max abs diff 3.4e-7; ~/.cache/huggingface absent before and after, re-read after the eval; eval without HF_HOME reproduced T1 0.229 / T2 0.320 / T3 0.554 from emb.npz (no encoder call), report.json byte-identical "
       "| KEEP by prereg letter (infra; advisor consulted before and after) | 1 "
       "| P9 wake (a) is now the count gate alone (57/9 vs 490/55 at 07:10Z, unmet): stay paused; holdout unspent; encoder scripts must set HF_HOME and HF_HUB_OFFLINE=1 in os.environ before imports |\n")
assert row.count(" | ") == 7

assert subprocess.run(check).returncode == 0
before, p = ledger.read_text(), prop.read_text()
assert before.endswith("\n") and "\n| 91 |" not in before
assert "## P13 update (r91)" not in p
shutil.copyfile(ledger, WT / "notes/r91_ledger_before.md")
with prop.open("a", encoding="utf-8") as f:
    f.write("""
## P13 update (r91): a lab copy of the encoder exists; live install still unverified
- What: lab scripts that need new embeddings set, in os.environ BEFORE any import:
  HF_HOME=/Volumes/sandbox/tek/rsi-lab/work/velocity/hf_home, HF_HUB_OFFLINE=1, HF_HUB_DISABLE_TELEMETRY=1
  (see wt/velocity scripts/r91_encoder.py). A shell `VAR=... python` prefix was refused by the harness in r91.
- Evidence: snapshot 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, model.safetensors sha256
  53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db, 91,614,142 bytes total; offline load OK, dim 384,
  600 re-encoded vectors match work/velocity/emb.npz (min cos 1.0, max abs diff 3.4e-7).
- Warning: the network works, so a default-path load without offline mode would likely download into ~/.cache,
  which breaks hard rule 2.
- Existing script: r87_run.py sets offline mode but no HF_HOME; it needs HF_HOME set before its imports.
- Live impact: still UNVERIFIED. An anonymous fetch works from this machine from a lab process, so a live restart may
  re-download by itself; the hermes process env and network were not tested.
- The frozen-split eval was never blocked: it reads emb.npz when keys match (harness.py:64). The cache gap blocks
  new text only (forward test, data refresh, predict/serve).
- Risk: none to the live system. Undo: delete work/velocity/hf_home.

## P9 addendum update (r91)
- Wake (a) is now the count gate alone for lab scripts that set the env above: tek primary asks >=490 over >=55
  sessions (57 / 9 at 07:10Z, unmet). Gate not amended. Wakes (b)-(d) unchanged. The pause stands.
""")
note.write_text("""# r91: null model round, one unblock attempt (P13)

Wake check (07:10Z, scripts/r90_gate.py, r90_count.py): data.db 203 rows, fired 25 (kanban 21, non-kanban 4, latest
11-21/22 by timestamp); offline encoder load at the default path FAILED (OSError); tek primary 57 asks / 9 sessions.
PROPOSALS/NORTHSTAR mtimes show no new Kevin reply file; no other channel was checked. No wake condition met.

Unblock (prereg d2122fc, committed before the first run):
- fetch (results/r91_fetch.json): anonymous, into work/velocity/hf_home, load OK, dim 384.
- verify (results/r91_verify.json, r91_verify_after_eval.json): offline OK; 200 seeded labelled turns, ask/reply/next,
  min cos 1.0, max abs diff 3.4e-7 vs emb.npz (10953 rows).
- ~/.cache/huggingface: FileNotFoundError before and after each run. Other paths under ~ were not scanned.

Eval: the briefed command, no HF_HOME. T1 0.229, T2 0.320, T3 0.554 / 0.146. emb.npz mtime unchanged (11-20), so no
encoder call: this does not test the lab copy. report.json copies before/after are byte-identical (cmp).
Redirected and env-prefixed forms of the command were refused by the harness, so there is no eval text or stderr file.

Not done: forward test, holdout, gate change, any live change.

## Ledger row

""" + row)
with ledger.open("a", encoding="utf-8") as f:
    f.write(row)
assert subprocess.run(check).returncode == 0
print("appended", now)
# Added after the run: this script is not meant to be rerun (the asserts above stop a second append).
