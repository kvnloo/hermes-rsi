import json, re, sqlite3, os
r = [json.loads(l) for l in open('/Volumes/sandbox/tek/rsi-lab/work/velocity/turns.jsonl')]
h = [x for x in r if x['agent'] == 'hermes']
print('hermes replies with [Name: marker', sum(bool(re.search(r'\[\w+:', x['reply'])) for x in h), len(h))
a = re.compile(r'\$ [^\n]*(pytest|npm (run )?test|go test|cargo test|make test|unittest|ruff|tsc|jest|vitest|py_compile)')
print('anchored $ test cmd', {g: sum(bool(a.search(x['reply'])) for x in r if x['agent'] == g) for g in ('hermes', 'omp', 'claude', 'codex')})
print('word ok (case-insens) in last 1500', sum(bool(re.search(r'\bok\b', x['reply'][-1500:], re.I)) for x in r))
db = sqlite3.connect('file:' + os.path.expanduser('~/.hermes/profiles/poteto/state.db') + '?mode=ro', uri=True)
print(db.execute("select sql from sqlite_master where name='messages'").fetchone()[0][:600])
rows = db.execute("select role,tool_name,substr(content,1,200) from messages where role='tool' and content like '%exit_code%' limit 3").fetchall()
print(rows)
print('tool rows w/ exit_code', db.execute("select count(*) from messages where role='tool' and content like '%exit_code%'").fetchone())
print('tool rows w/ exit_code + test cmd in prior call args', db.execute("select count(*) from messages where role='assistant' and (tool_calls like '%pytest%' or tool_calls like '%npm test%' or tool_calls like '%go test%')").fetchone())
