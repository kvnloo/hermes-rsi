"""r11 post hoc (labelled): who repeats in test deny arm; by day; distinct-command concentration. Usage: python -I r11_post.py rows.json"""
import json, sys, datetime, collections
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
R = json.load(open(sys.argv[1]))
by = collections.defaultdict(list)
for r in R:
    by[(r["p"], r["sid"])].append(r)
rows = []
for k, rs in by.items():
    rs.sort(key=lambda r: (r["mid"], r["ts"]))
    blk = [r for r in rs if r["py"] and r["o"] in ("deny", "timeout")]
    if not blk or blk[0]["ts"] < CUT:
        continue
    f = blk[0]
    rep = [r for r in rs if r["mid"] > f["mid"] and r["py"] and r["o"] in ("deny", "timeout")]
    rows.append((k, f, rep, len(rs)))
for arm in ("deny", "timeout"):
    x = [t for t in rows if t[1]["o"] == arm]
    print(arm, "sessions", len(x), "profiles", collections.Counter(t[0][0] for t in x), "repeaters", sum(1 for t in x if t[2]))
    print("  repeat counts", sorted([len(t[2]) for t in x if t[2]], reverse=True))
    print("  day", collections.Counter(datetime.datetime.fromtimestamp(t[1]["ts"], datetime.UTC).strftime("%m-%d") for t in x))
    print("  total terminal calls/session median", sorted(t[3] for t in x)[len(x) // 2])
    for t in [t for t in x if t[2]][:4]:
        print("  FIRST", t[1]["cmd"][:110].replace("\n", " "))
        print("  REP  ", t[2][0]["cmd"][:110].replace("\n", " "), "|", t[2][0]["o"], round(t[2][0]["ts"] - t[1]["ts"]), "s later")
