"""Check tracks/velocity/LEDGER.md integrity (read only). Usage: python3 -I scripts/ledger_check.py [path]
Exit 0 only if: one header, rounds run 1..N in order, no row equals another track's row, and no row cites
commits of which none is on exp/velocity (a copied-in foreign row)."""
import re
import subprocess
import sys
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
WT = LAB / "wt/velocity"
ROW = re.compile(r"^\|\s*(\d+)\s*\|")
HEADER = "| round |"


def git_ok(*args):
    return subprocess.run(["git", "-C", str(WT), *args], capture_output=True).returncode == 0


def check(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    rows = [(int(m.group(1)), s) for s in lines if (m := ROW.match(s))]
    other = set()
    for t in ("failures", "tokenomics"):
        other |= {s for s in (LAB / f"tracks/{t}/LEDGER.md").read_text().split("\n") if ROW.match(s)}
    nums = [n for n, _ in rows]
    foreign, no_sha = [], []
    for n, s in rows:
        cols = s.split(" | ")
        change = cols[3] if len(cols) > 3 else ""
        shas = [h for h in re.findall(r"\b[0-9a-f]{7}\b", change) if git_ok("cat-file", "-e", h + "^{commit}")]
        if not shas:
            no_sha.append(n)
        elif not any(git_ok("merge-base", "--is-ancestor", h, "exp/velocity") for h in shas):
            foreign.append(n)
    stray = [s[:60] for s in lines if s.strip() and not ROW.match(s)
             and not s.startswith(HEADER) and not s.startswith("|---")]
    res = {
        "headers": sum(s.startswith(HEADER) for s in lines),
        "rows": len(rows),
        "distinct_rounds": len(set(nums)),
        "in_order_1_to_N": nums == list(range(1, len(nums) + 1)),
        "copied_from_other_track": sorted({n for n, s in rows if s in other}),
        "foreign_sha_rounds": sorted(set(foreign)),
        "rounds_without_resolvable_sha": sorted(set(no_sha)),
        "reconstructed": [n for n, s in rows if "RECONSTRUCTED" in s],
        "stray_lines": stray,
    }
    res["ok"] = (res["headers"] == 1 and res["in_order_1_to_N"] and not res["copied_from_other_track"]
                 and not res["foreign_sha_rounds"] and not stray)
    return res


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else LAB / "tracks/velocity/LEDGER.md"
    out = check(p)
    for k, v in out.items():
        print(f"{k}: {v}")
    sys.exit(0 if out["ok"] else 1)
