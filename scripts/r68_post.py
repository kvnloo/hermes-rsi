# r68 post hoc summary of results/r68_out.json (run after the primary)
import json
r = json.load(open("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r68_out.json"))
for k, v in r["tek_by_req"].items():
    a, b = v["recent"], v["earlier"]
    if a["n"] + b["n"] >= 15:
        print("req", k, "recent", a["n"], a.get("share_ge400"), a.get("median_s"), "| earlier", b["n"], b.get("share_ge400"), b.get("median_s"))
for k, v in r["tek_by_name"].items():
    print("name", k, v["recent"].get("n"), v["recent"].get("share_ge400"), "|", v["earlier"].get("n"), v["earlier"].get("share_ge400"))
for k, v in r["day"].items():
    if k.startswith("tek"):
        print("day", k, v["n"], v["median_s"], v["share_ge400"])
