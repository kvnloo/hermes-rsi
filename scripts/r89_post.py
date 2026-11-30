"""r89 POST HOC: (a) widest bound, every terminal and execute_code result counted as a file read, so rg/grep/awk/python
reads are included; (b) chars of unparsed counted results. Same rows and matching as r89_termread.py; no verdict."""
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here / "r89_termread.py").read_text()


def sub(old, new):
    global src
    assert src.count(old) == 1, old
    src = src.replace(old, new)


sub('is_loose = "open(" in cmd or "read_file" in cmd', "is_loose = True")
sub("is_loose = is_loose or is_strict", "is_loose = True")
sub('a[k + "_unparsed"] += 1', 'a[k + "_unparsed"] += 1\n                    a[k + "_unparsed_chars"] += len(content)')
sub("results/r89_termread.json", "results/r89_post.json") if "results/r89_termread.json" in src else sub(
    '"r89_termread.json"', '"r89_post.json"')
sub("results/r89_hits.json", "results/r89_post_hits.json")
sub('out["verdict"] = (', 'out["verdict"] = "none (post hoc)"\n_unused = (')
exec(compile(src, "r89_termread.py[post]", "exec"), {"__name__": "__main__", "__file__": str(here / "r89_termread.py")})
