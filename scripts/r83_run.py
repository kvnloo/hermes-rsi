"""r83 re-read of the r82 gate (wake condition: gpt determinate >=30). Not a new hypothesis.
Runs scripts/r82_run.py source unchanged except the output path, so the committed r82 result is not overwritten."""
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here / "r82_run.py").read_text()
assert src.count("results/r82_out.json") == 1
src = src.replace("results/r82_out.json", "results/r83_out.json")
exec(compile(src, "r82_run.py[r83 out]", "exec"), {"__name__": "__main__"})
