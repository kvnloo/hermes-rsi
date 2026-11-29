#!/bin/bash
# Real-surface test of the rsi stop gate. Usage: rsi-e2e-ab.sh <task: calc|ui> <treat_fraction> <runs>
# Prints, per run: whether the gate fired, the predicted evidence kind, whether evidence existed,
# tools after the last edit, and final reply length.
set -u
: "${PROF:?set PROF to a throwaway Hermes profile}"; H=${HERMES_ROOT:-$HOME/.hermes}/profiles/$PROF
task=$1 frac=$2 runs=$3
S=$HERMES_HOME/cache/scratch
R=$S/rsi-e2e-$task
rm -rf "$R"; mkdir -p "$R"; cd "$R" && git init -q
if [ "$task" = calc ]; then
  printf 'def add(a, b):\n    return a - b\n' > calc.py
  echo "fix the bug in calc.py so add() adds. keep it short." > ../q-$task.txt
else
  printf '<!doctype html>\n<html><body>\n<form><input name="q"><button>Submit</button></form>\n</body></html>\n' > index.html
  echo "in index.html make the Submit button red with rounded corners. keep it short." > ../q-$task.txt
fi
git add -A && git commit -qm init
hermes -p $PROF config set plugins.entries.rsi.settings.treat_fraction "$frac" >/dev/null 2>&1
for i in $(seq "$runs"); do
  git checkout -q . && git clean -qfd
  sid=$(hermes -p $PROF chat --query-file ../q-$task.txt --oneshot -Q --max-turns 16 2>&1 | grep -o 'local-[0-9a-f]*' | tail -1)
  len=$(sqlite3 "file:$H/state.db?mode=ro" "select length(content) from messages where session_id='$sid' and role='assistant' and content<>'' order by id desc limit 1")
  tools=$(sqlite3 "file:$H/state.db?mode=ro" "select group_concat(tool_name, ',') from (select tool_name from messages where session_id='$sid' and role='tool' order by id)")
  dec=$(sqlite3 "$H/plugin-data/rsi/data.db" "select arm||' fired='||fired||' kind='||evidence||' had_evidence='||evidence_present from decisions where session_id='$sid' order by ts limit 1")
  echo "task=$task frac=$frac run=$i final_chars=$len [$dec] tools=$tools"
done
hermes -p $PROF config set plugins.entries.rsi.settings.treat_fraction 0.5 >/dev/null 2>&1
