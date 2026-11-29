"""python -m rsi_sidecar <command> --work DIR [--sources JSON]

extract   read configured sources -> turns.jsonl
label     LLM-label turns missing a label -> labels.json
eval      run the frozen harness, print and save report.json
train     eval, export a bundle with the best JEPA arm, retain it if it does not regress
serve     run the unix-socket predictor on DIR/sidecar.sock
predict   one-off prediction from JSON on stdin (debugging)
"""
import argparse
import json
import sys
from pathlib import Path

from . import labels as L
from .sources import Turn, collect

DEFAULT_SOURCES = [{"type": "agentsview", "path": "~/.agentsview-data/sessions.db"}]
JEPA_ARMS = ("jepa-mse", "jepa-nce", "jepa-nce+hist")


def turns_of(work: Path) -> list[Turn]:
    return [Turn.from_json(l) for l in open(work / "turns.jsonl")]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rsi_sidecar")
    ap.add_argument("command", choices=["extract", "label", "eval", "train", "serve", "predict", "report"])
    ap.add_argument("--state", type=Path, default=None, help="report: the profile's state.db")
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--sources", default=json.dumps(DEFAULT_SOURCES))
    ap.add_argument("--limit", type=int, default=None, help="label: max new batches")
    ap.add_argument("--toolfail", action="store_true", help="eval: run only the tool-failure gate tier (frozen row snapshot)")
    a = ap.parse_args(argv)
    work = a.work.expanduser()
    work.mkdir(parents=True, exist_ok=True)

    if a.command == "extract":
        turns = collect(json.loads(a.sources))
        (work / "turns.jsonl").write_text("".join(t.to_json() + "\n" for t in turns))
        print(json.dumps({"turns": len(turns), "sessions": len({t.sid for t in turns})}))
    elif a.command == "label":
        print(json.dumps(L.label(turns_of(work), work / "labels.json", limit=a.limit)))
    elif a.command == "eval" and a.toolfail:
        from . import toolfail_tier
        print(json.dumps(toolfail_tier.run(work), indent=1))
    elif a.command in ("eval", "train"):
        from . import artifacts, harness
        d = harness.load(work, turns_of(work), L.load(work / "labels.json"))
        report = harness.run(d)
        (work / "report.json").write_text(json.dumps(report, indent=1))
        print(harness.render(report))
        if a.command == "train":
            arm = max(JEPA_ARMS, key=lambda k: report["T1_retrieval"][k][0])
            bundle = artifacts.export(work, d, report, arm=arm)
            print(f"\nexported {bundle.name} with arm {arm}")
            print(artifacts.retain(work, bundle, arm)[1])
    elif a.command == "report":
        from .abreport import report
        print(report(work, a.state))
    elif a.command == "serve":
        from .serve import serve
        serve(work, work / "sidecar.sock")
    elif a.command == "predict":
        from .serve import Bundle
        req = json.load(sys.stdin)
        print(json.dumps(Bundle(work).predict(req["ask"], req["reply"], req.get("tools", []), req.get("history", [])), indent=1))


if __name__ == "__main__":
    main()
