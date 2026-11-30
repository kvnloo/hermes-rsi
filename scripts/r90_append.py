"""r90: write the note, append the PROPOSALS addendum and one ledger row (append only). Run once."""
import time
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
ledger = LAB / "tracks/velocity/LEDGER.md"
prop = LAB / "tracks/velocity/PROPOSALS.md"
note = LAB / "wt/velocity/notes/r90.md"
now = time.strftime("%FT%TZ", time.gmtime())

row = (f"| 90 | {now} (date -u at row write; checks 07:03-07:05Z) "
       "| none run (null model round): has any wake condition or the forward-test gate changed "
       "| scripts/r90_gate.py, r90_count.py, r90_append.py, notes/r90.md, final commit; no model change "
       "| no model metric, no scoring: data.db 200 rows (immutable, lower bound), fired 25, +3 vs r57 (bar 10), last non-kanban fire 11-21; "
       "encoder offline load FAILED (OSError; resolved HF_HUB_CACHE is the default path, the 4 HF/XDG cache vars unset); "
       "tek forward-test primary 57 asks / 9 sessions (gate 490/55) at 10.4 h after SNAP; "
       "r57's older tek clause (>=100/10) is passed on the all-source count 386/92 but not on primary, and r66/r87 gates replace it "
       "| INCONCLUSIVE (null round; advisor consulted before and after) | 1 "
       "| pause velocity (P9 addendum): resume when the encoder loads offline (P13) AND primary >=490/55 "
       "(linear guess from one 10 h window: about 3 more days); holdout unspent |\n")
assert row.count(" | ") == 7

before = ledger.read_text()
assert before.endswith("\n") and "\n| 90 |" not in before
p = prop.read_text()
assert "## P9 addendum (r90)" not in p
with prop.open("a", encoding="utf-8") as f:
    f.write("""
## P9 addendum (r90): pause the velocity loop until the forward test can run
- What: stop scheduling velocity rounds. Resume when both hold: (a) all-MiniLM-L6-v2 loads offline (P13), (b) tek
  primary asks >=490 and sessions >=55 (scripts/r90_count.py).
- Evidence: rounds 88, 89 and 90 ran no model experiment. At r90: encoder load fails; primary 57 asks / 9 sessions
  10.4 h after SNAP; 3 new fired decisions since r57 (bar 10). ETA about 3 more days is a linear guess from that one
  window, not a forecast.
- Risk: none to the live system; a wake could be noticed late. Undo: restart the loop.
""")
with ledger.open("a", encoding="utf-8") as f:
    f.write(row)
note.write_text("""# r90: null model round, wake check

Commands (venv python -I -B): scripts/r90_gate.py (07:03:21Z), scripts/r87_count.py, scripts/r90_count.py,
scripts/ledger_check.py (ok True, 89 rows, before the append). No latency or test-split score computed.

- decisions 200 rows, fired 25 in 25 sessions. Non-kanban fired 4 (cli 1, subagent 1, tui 2), latest 11-21.
  Kanban 140 rows / 21 fired. Immutable read: lower bound.
- Encoder: HF_HOME, HF_HUB_CACHE, XDG_CACHE_HOME, SENTENCE_TRANSFORMERS_HOME unset; resolved cache
  /Users/kvn/.cache/huggingface/hub; offline load raised OSError. A listing of that directory was refused by the
  harness sandbox this round and was not retried, so why the load fails (absent or unreadable) is not re-established.
  The lab search (find, depth 5, name *MiniLM*) found no copy.
- Tek since SNAP 1795984893: all strict sources 386 asks / 92 sessions (local 69 sessions); primary (gui/tui/desktop,
  non-straddling, idle >=30 min) 57 asks / 9 sessions.
- ETA: (490-57)/(57/10.38 h) = 79 h; (55-9)/(9/10.38 h) = 53 h; the later one is about 3.3 days. One window.

## Ledger row

""" + row)
print("appended")
