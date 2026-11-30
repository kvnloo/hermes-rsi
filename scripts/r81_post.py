"""r81 post hoc (after score): show the lines that triggered PASS for hand-check rows whose 500-char tail showed no summary."""
import sys
sys.argv = ["x", "score"]
src = open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r81_parse2.py").read()
exec(src)
for i in (1, 5, 17):
    r = hc[i]
    print(i, r["cmd"][:100].replace("\n", " "))
    for m in NODE.finditer(r["o"]):
        print("   ", m.group(0))
    print("   v1:", r["l1"], "rc:", RC.findall(r["o"]))
