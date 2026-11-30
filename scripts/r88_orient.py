"""r88 orientation: compare ledger files line by line (read only)."""
import re

L = "/Volumes/sandbox/tek/rsi-lab/tracks/%s/LEDGER.md"


def rows(track):
    out = []
    for i, line in enumerate(open(L % track, encoding="utf-8").read().split("\n"), 1):
        m = re.match(r"^\|\s*(\d+)\s*\|", line)
        if m:
            out.append((i, int(m.group(1)), line))
        elif line.strip():
            print(track, "non-row line", i, repr(line[:80]))
    return out


data = {t: rows(t) for t in ("velocity", "failures", "tokenomics")}
for t, rs in data.items():
    nums = [n for _, n, _ in rs]
    print(t, "rows", len(rs), "distinct nums", len(set(nums)), "distinct text", len({r[2] for r in rs}))
v = data["velocity"]
f = {r[2] for r in data["failures"]}
shared = [(i, n) for i, n, s in v if s in f]
print("velocity rows byte-identical to a failures row:", len(shared))
print(" line numbers", [i for i, _ in shared])
# block structure: where does the round number go backwards
prev = 0
for i, n, s in v:
    if n != prev + 1:
        print("velocity jump at line", i, prev, "->", n)
    prev = n
