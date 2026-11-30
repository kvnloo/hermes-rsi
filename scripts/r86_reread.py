"""r86 PREREG (committed before first run). Read-only tek state.db. Descriptive, chars proxy, NOT harness.json.
Gap left by r2: re-reading the same file with different offset/limit (r2 note: says nothing about near-duplicate reads).
Hypothesis: redundant read_file line chars are >= 0.05 of all tool-result chars, sessions started >= 2026-11-24 00:00 UTC
(r2's cut). Redundant = a returned 'N|text' line whose (session, path string, N, text) was already returned earlier in
that session. Changed lines differ, so they do not count. Chars = len(line). KEEP >= 0.05, else DROP.
Upper-bound leaning: re-reads after compaction (legitimate) count. Missed: shifted line numbers, path aliases
(relative vs absolute), reads via terminal/execute_code. Secondary (no bar): same share ignoring N (text >= 20 chars,
same path), and read_file's total share. Rows: active=1 or compacted=1, no summaries; identical
(session, call id, content) rows counted once (compaction copies)."""
import collections, datetime, json, re, sqlite3
from pathlib import Path

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
CUT = datetime.datetime(2026, 11, 24, tzinfo=datetime.timezone.utc).timestamp()
LINE = re.compile(r"^\s*(\d+)\|(.*)$")
a = collections.Counter()
for (sid,) in db.execute("select id from sessions where started_at>=?", (CUT,)).fetchall():
    calls, done, seen, seen_text = {}, set(), set(), set()
    a["sessions"] += 1
    for role, content, tcs, cid, tname in db.execute(
            "select role,content,tool_calls,tool_call_id,tool_name from messages where session_id=? and "
            "(active=1 or compacted=1) and coalesce(_compressed_summary,0)=0 order by id", (sid,)):
        if role == "assistant" and tcs:
            try:
                for c in json.loads(tcs):
                    f = c.get("function", {})
                    name, args = f.get("name"), json.loads(f.get("arguments") or "{}")
                    if name == "tool_call" and len(args.get("calls", [])) == 1:
                        name, args = args["calls"][0].get("name"), args["calls"][0].get("arguments", {})
                    if name == "read_file":
                        calls[c.get("id") or c.get("call_id")] = args.get("path")
            except Exception:
                a["bad_tool_calls"] += 1
        elif role == "tool" and content:
            if (cid, content) in done:
                a["copy_rows_skipped"] += 1
                continue
            done.add((cid, content))
            a["tool_chars"] += len(content)
            if tname != "read_file":
                continue
            a["read_rows"] += 1
            a["read_chars"] += len(content)
            path = calls.get(cid)
            try:
                lines = json.JSONDecoder().raw_decode(content)[0]["content"].split("\n")
            except Exception:
                a["read_unparsed"] += 1
                continue
            if not path:
                a["read_nopath"] += 1
                continue
            new, new_text = set(), set()
            for ln in lines:
                m = LINE.match(ln)
                if not m:
                    continue
                k, t = (path, int(m[1]), m[2]), (path, m[2])
                a["read_line_chars"] += len(ln)
                if k in seen:
                    a["redundant_chars"] += len(ln)
                if len(m[2]) >= 20 and t in seen_text:
                    a["redundant_text_chars"] += len(ln)
                new.add(k)
                new_text.add(t)
            seen |= new
            seen_text |= new_text
n = a["tool_chars"] or 1
out = dict(a)
out.update(share=a["redundant_chars"] / n, share_text=a["redundant_text_chars"] / n, read_share=a["read_chars"] / n)
out["verdict"] = "KEEP" if out["share"] >= 0.05 else "DROP"
(Path(__file__).resolve().parent.parent / "results" / "r86_reread.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
