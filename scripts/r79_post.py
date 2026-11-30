"""r79 POST HOC (after the prereg run flagged INCONCLUSIVE(junk regex): the prereg classifier's PRE prefix list missed
absolute-path pythons, flags like -I/-q and env -u, so real runners landed in 'mention'). Same data, same bars,
looser runner test: a segment is the runner if the test regex matches in it (quotes stripped) and it does not start
with grep/echo/cat/rg/sed/git/ls/printf/pip/brew/head/tail/wc/find/which/ssh-with-quoted-remainder (ssh body is
quoted so it is stripped). Output to r79_post.json."""
import re

src = open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/scripts/r79_run.py").read()
src = src.replace("r79_out.json", "r79_post.json")
src = src.replace(r'MENTION = re.compile(r"\s*(grep|echo|cat|rg|sed|git|ls|printf)\b")',
                  r'MENTION = re.compile(r"\s*(grep|echo|cat|rg|sed|git|ls|printf|pip3?|brew|head|tail|wc|find|which|rm|mkdir)\b")')
src = src.replace("if RX.match(PRE.sub(\"\", t, count=1)):", "if RX.search(t):")
assert "RX.search(t):" in src and "pip3?" in src
exec(compile(src, "r79_post_exec", "exec"))
