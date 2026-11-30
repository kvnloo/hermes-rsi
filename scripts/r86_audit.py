"""r86 wake check: r85_audit.py source unchanged except the output path."""
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here / "r85_audit.py").read_text()
assert src.count('"r85_audit.json"') == 1
src = src.replace('"r85_audit.json"', '"r86_audit.json"')
target = str(here / "r85_audit.py")
exec(compile(src, target, "exec"), {"__name__": "__main__", "__file__": target})
