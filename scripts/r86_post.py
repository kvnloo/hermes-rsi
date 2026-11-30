"""r86 POST HOC (not in verdict): what are the repeat live_guard blocks, and which live-path calls pass?"""
import collections
import gzip
import json
import re
import sqlite3
from pathlib import Path

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r86_post.json")
LIVE = ".hermes/hermes-agent"
sp = json.loads((W / "toolfail_split.json").read_text())
rows = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
te = [r for r in rows if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
need = {(r["profile"], r["sid"], r["tcid"]) for r in te if r["tool"] == "terminal"}
full, tag = {}, {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{Path.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    ids = {t for pp, _, t in need if pp == p}
    for tcs, in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                k = tc.get("id") or tc.get("call_id")
                if k in ids:
                    full[(p, k)] = tc.get("function", {}).get("arguments") or ""
        except Exception:
            pass
    for t, sid, ct in c.execute("select tool_call_id, session_id, content from messages where role='tool' and active=1"):
        if (p, sid, t) in need and ct and "[live-" in ct:
            m = re.search(r"\[live-[a-z]+\]", ct)
            tag[(p, sid, t)] = m.group(0) if m else None


def command(r):
    a = full.get((r["profile"], r["tcid"]), r["args"])
    try:
        return json.loads(a).get("command") or a
    except Exception:
        return a


def heads(cmd):
    """Command words of each shell segment (rough split; quotes are not parsed)."""
    out = []
    for seg in re.split(r"&&|\|\||;|\||\n", cmd):
        w = seg.split()
        while w and (re.match(r"^[A-Za-z_]\w*=", w[0]) or w[0] in ("do", "then", "time")):
            w = w[1:]
        if not w:
            continue
        if w[0] == "git":
            i = 1
            while i < len(w) and w[i].startswith("-"):
                i += 2 if w[i] in ("-C", "-c") else 1
            out.append("git " + (w[i] if i < len(w) else "?"))
        else:
            out.append(w[0][:20])
    return out


sess = collections.defaultdict(list)
for r in te:
    sess[(r["profile"], r["sid"])].append(r)
res = collections.Counter()
trans, single_block, single_pass = collections.Counter(), collections.Counter(), collections.Counter()
live_after = collections.Counter()
for key, v in sess.items():
    v.sort(key=lambda r: r["ts"])
    for r in v:  # all test terminal calls naming the live path, single-segment forms
        if r["tool"] == "terminal":
            c = command(r)
            if LIVE in c:
                res["all_live_path_terminal"] += 1
                res["all_live_path_blocked"] += r["cls"] == "live_guard"
                h = heads(c)
                if len(h) == 1:
                    (single_block if r["cls"] == "live_guard" else single_pass if r["cls"] is None else collections.Counter())[h[0]] += 1
    first = next((r for r in v if r["cls"] == "live_guard"), None)
    if first is None:
        continue
    later = [r for r in v if r["ts"] > first["ts"]][:20]
    for r in later:
        if r["tool"] == "terminal" and LIVE in command(r):
            live_after["blocked" if r["cls"] == "live_guard" else "other_fail" if r["cls"] else "passed"] += 1
    j = next((i for i, r in enumerate(later) if r["cls"] == "live_guard"), None)
    if j is None:
        continue
    rep = later[j]
    between = later[:j]
    res["repeat_units"] += 1
    res["read_file_or_search_between"] += any(r["tool"] in ("read_file", "search_files") for r in between)
    res["no_call_between"] += not between
    trans[(tag.get((key[0], key[1], first["tcid"])), tag.get((key[0], key[1], rep["tcid"])))] += 1
    res["repeat_same_args"] += command(first) == command(rep)
    res["repeat_single_segment"] += len(heads(command(rep))) == 1
extra = sum(r["cls"] == "live_guard" for r in te) - sum(any(r["cls"] == "live_guard" for r in v) for v in sess.values())
out = {"counts": dict(res), "repeat_rows_beyond_first": extra,
       "tag_transitions": {"%s -> %s" % k: n for k, n in trans.most_common()},
       "live_path_terminal_in_20_after_first_block": dict(live_after),
       "single_segment_live_path_blocked_heads": single_block.most_common(15),
       "single_segment_live_path_passed_heads": single_pass.most_common(15),
       "full_args_found": sum((r["profile"], r["tcid"]) in full for r in te if r["tool"] == "terminal"),
       "terminal_rows": sum(r["tool"] == "terminal" for r in te)}
OUT.write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
