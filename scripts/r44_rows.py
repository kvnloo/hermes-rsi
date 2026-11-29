import sqlite3, datetime, sys
c = sqlite3.connect('file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?immutable=1', uri=True)
cols = [r[1] for r in c.execute('pragma table_info(decisions)')]
print(cols)
for r in c.execute('select * from decisions order by ts desc limit 3'):
    d = dict(zip(cols, r))
    print({k: str(v)[:60] for k, v in d.items()})
print(datetime.datetime.fromtimestamp(1795975354, datetime.timezone.utc))
