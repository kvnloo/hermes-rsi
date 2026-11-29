"""r14 probes: (1) join coverage of labelled hermes turns to state.db sessions, (2) raw text of timeout/flag results."""
import json
import sqlite3

W = "/Volumes/sandbox/tek/rsi-lab/work/failures/"
rows = [json.loads(line) for line in open(W + "turns.jsonl")]
lab = json.load(open(W + "labels.json"))
cut = json.load(open(W + "harness.json"))["cutoff"]
ids = set()
dbs = {}
for p in ("tek", "poteto", "pc"):
    dbs[p] = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    ids |= {i for (i,) in dbs[p].execute("select id from sessions")}
m = [x for x in rows if x["agent"] == "hermes" and x["sid"].split("hermes:", 1)[1] in ids]
print("joined", len(m), "labelled", sum(x["key"] in lab for x in m), "test-side", sum(x["started"] >= cut for x in m))
print([(x["started"][:16], x["key"] in lab) for x in m])
for p, c in dbs.items():
    for pat in ("%timed out without user response%", "%script execution via%", "%flagged as dangerous%", "%denied by user%"):
        n = c.execute("select count(*) from messages where role='tool' and content like ?", (pat,)).fetchone()[0]
        r = c.execute("select content from messages where role='tool' and content like ? limit 1", (pat,)).fetchone()
        print(p, pat, n, (r[0][:900] if r else None))
