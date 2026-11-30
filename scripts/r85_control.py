"""r85 post hoc positive control (not for verdict): is the zero pair-copy count a matcher bug or a real zero?
Counts test rows eligible under the 40-char floor and single-field matches against train. Reads turns/labels only.
usage: python -B r85_control.py <work> <out.json>"""
import json
import re
import sys
from pathlib import Path

work = Path(sys.argv[1])
cut = json.loads((work / "harness.json").read_text())["cutoff"]
labels = json.loads((work / "labels.json").read_text())
rows = [json.loads(line) for line in open(work / "turns.jsonl")]
rows = [r for r in rows if r["key"] in labels]


def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


tr = [r for r in rows if r["started"] < cut]
te = [r for r in rows if r["started"] >= cut]
res = {"train_rows": len(tr), "test_rows": len(te)}
both = [r for r in te if len(norm(r["ask"])) >= 40 and len(norm(r["next"])) >= 40]
res["test_eligible_both_ge40"] = len(both)
for f in ("ask", "next"):
    bank = {norm(r[f]) for r in tr}
    res[f"{f}_match_any_len"] = sum(norm(r[f]) in bank for r in te)
    res[f"{f}_match_ge40"] = sum(len(norm(r[f])) >= 40 and norm(r[f]) in bank for r in te)
pairs = {(norm(r["ask"]), norm(r["next"])) for r in tr}
res["pair_match_any_len"] = sum((norm(r["ask"]), norm(r["next"])) in pairs for r in te)
Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
