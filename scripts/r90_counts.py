import sqlite3

d = sqlite3.connect(
    "file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?immutable=1", uri=True
)
for r in d.execute("select arm,fired,count(*),datetime(max(ts),'unixepoch') from decisions group by 1,2"):
    print(r)
