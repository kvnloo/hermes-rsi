"""r11 train-only look (ts < 11-28): sample deny/timeout texts for pycmd, counts by src/outcome. Usage: python -I r11_look.py rows.json"""
import json, sys, datetime, collections
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
R = [r for r in json.load(open(sys.argv[1])) if r["ts"] < CUT]
c = collections.Counter((r["src"], r["py"], r["o"]) for r in R)
for k, v in sorted(c.items()):
    print(k, v)
for o in ("deny", "timeout"):
    for s in ("kanban", "subagent"):
        x = [r for r in R if r["py"] and r["o"] == o and r["src"] == s]
        print("==", o, s, len(x))
        for r in x[:3]:
            print("  CMD", r["cmd"][:160].replace("\n", " "))
            print("  TXT", r["txt"][:350].replace("\n", " "))
