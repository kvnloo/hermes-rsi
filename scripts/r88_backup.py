"""r88: byte copy of the live velocity ledger into the worktree before any change."""
from pathlib import Path

src = Path("/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md")
dst = Path(__file__).resolve().parent / "r88_ledger_before.md"
assert not dst.exists(), "backup already exists"
dst.write_bytes(src.read_bytes())
print(len(dst.read_bytes()))
