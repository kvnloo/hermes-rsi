"""r89 PREREG (committed before first run). Read-only tek state.db. Descriptive, chars proxy, NOT harness.json.
Gap left by r86 (file reads via terminal/execute_code). r2 covered only byte-identical repeat results.
Hypothesis: lines re-delivered by terminal file reads are >= 0.05 of all tool-result chars, tek sessions started
>= 2026-11-24 00:00 UTC. Redundant line = stripped output line of >= 20 chars already returned earlier in the SAME
session by any file read (read_file body with 'N|' removed, or any loose read output). Path-free (upper-bound
leaning: aliases count, coincidental repeats count). Re-reads after compaction count as redundant.
STRICT (primary): terminal commands made only of cat / sed -n / head / tail / nl on a file, plus cd/echo/printf/true,
pipes only into those. LOOSE (upper bound): any terminal command invoking one of those words at a command position,
or execute_code whose code has open( or read_file. All output lines of such a result count.
Verdict: KEEP if strict >= 0.05; DROP if loose < 0.05; else INCONCLUSIVE.
Denominator: chars of all tool-result content (JSON-escaped, as in r86); numerator is decoded line chars.
Rows: active=1 or compacted=1, no summaries, id order; identical (session, call id, content) counted once; a result
maps to the latest preceding call with its id. Stored (possibly truncated) output is used as is.
Hand-check: 20 random strict hits (seed 89) written to $TMPDIR, not committed."""
import collections, datetime, json, random, re, shlex, sqlite3
from pathlib import Path

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
CUT = datetime.datetime(2026, 11, 24, tzinfo=datetime.timezone.utc).timestamp()
NUM = re.compile(r"^\s*\d+\|")
READ = {"cat", "sed", "head", "tail", "nl"}
NEUTRAL = {"cd", "echo", "printf", "true"}
LOOSE = re.compile(r"(?:^|[;&|\n(]\s*)(?:cat|sed\s+-n|head|tail|nl)\s")


def strict(cmd):
    cmd = re.sub(r"2>\s*/dev/null|2>&1", " ", cmd.replace("\\\n", " ")).strip().replace("\n", " ; ")
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        toks = list(lex)
    except ValueError:
        return False
    segs, cur, piped = [], [], False
    for t in toks + [";"]:
        if t and set(t) <= set("();<>|&"):
            if t not in (";", "&&", "||", "|"):
                return False
            if cur:
                segs.append((cur, piped))
            cur, piped = [], t == "|"
        else:
            cur.append(t)
    reads = 0
    for seg, into in segs:
        head, args = seg[0], seg[1:]
        if head in NEUTRAL and not into:
            continue
        if head not in READ:
            return False
        if head == "sed" and ("-n" not in args or any(a.startswith(("-i", "--in-place")) for a in args)):
            return False
        pos = [a for a in args if not a.startswith("-") and not a.isdigit()]
        if head == "sed":
            pos = pos[1:]
        if not into:
            if not pos:
                return False
            reads += 1
    return reads > 0


def body(content):
    try:
        d = json.JSONDecoder().raw_decode(content)[0]
        return d.get("output", d.get("content")) if isinstance(d, dict) else None
    except Exception:
        return None


a = collections.Counter()
hits = []
for (sid,) in db.execute("select id from sessions where started_at>=?", (CUT,)).fetchall():
    calls, done, seen = {}, set(), {}
    a["sessions"] += 1
    for rid, role, content, tcs, cid in db.execute(
            "select id,role,content,tool_calls,tool_call_id from messages where session_id=? and "
            "(active=1 or compacted=1) and coalesce(_compressed_summary,0)=0 order by id", (sid,)):
        if role == "assistant" and tcs:
            try:
                for c in json.loads(tcs):
                    f = c.get("function", {})
                    name, args = f.get("name"), json.loads(f.get("arguments") or "{}")
                    if name == "tool_call" and len(args.get("calls", [])) == 1:
                        name, args = args["calls"][0].get("name"), args["calls"][0].get("arguments", {})
                    calls[c.get("id") or c.get("call_id")] = (name, args)
            except Exception:
                a["bad_tool_calls"] += 1
        elif role == "tool" and content:
            if (cid, content) in done:
                a["copy_rows_skipped"] += 1
                continue
            done.add((cid, content))
            a["tool_chars"] += len(content)
            name, args = calls.get(cid, (None, {}))
            if name is None:
                a["unmapped_rows"] += 1
                continue
            is_strict = is_loose = False
            cmd = ""
            if name == "terminal":
                cmd = str(args.get("command", ""))
                is_loose = bool(LOOSE.search(cmd))
                is_strict = strict(cmd)
                is_loose = is_loose or is_strict
                a["terminal_chars"] += len(content)
            elif name == "execute_code":
                cmd = str(args.get("code", ""))
                is_loose = "open(" in cmd or "read_file" in cmd
            elif name != "read_file":
                continue
            if not (is_loose or name == "read_file"):
                continue
            kinds = [k for k, on in (("strict", is_strict), ("loose", is_loose)) if on]
            for k in kinds:
                a[k + "_rows"] += 1
                a[k + "_chars"] += len(content)
                if name == "execute_code":
                    a["loose_exec_rows"] += 1
            out = body(content)
            if not isinstance(out, str):
                for k in kinds:
                    a[k + "_unparsed"] += 1
                continue
            if is_strict and "truncated" in out.lower():
                a["strict_with_truncated_word"] += 1
            new = {}
            for ln in out.split("\n"):
                t = (NUM.sub("", ln) if name == "read_file" else ln).strip()
                if len(t) < 20:
                    continue
                if t in seen:
                    for k in kinds:
                        a[k + "_redundant"] += len(ln)
                        a[k + "_redundant_from_" + seen[t][0]] += len(ln)
                    if is_strict:
                        hits.append((sid, seen[t][1], rid, seen[t][2][:300], cmd[:300], t[:160]))
                new[t] = (name, rid, cmd or str(args.get("path")))
            for t, v in new.items():
                seen.setdefault(t, v)
n = a["tool_chars"] or 1
out = dict(a)
out.update({k + "_share": a[k + "_redundant"] / n for k in ("strict", "loose")})
out.update({k + "_ceiling": a[k + "_chars"] / n for k in ("strict", "loose", "terminal")})
out["strict_hit_lines"] = len(hits)
out["verdict"] = ("KEEP" if out["strict_share"] >= 0.05 else "DROP" if out["loose_share"] < 0.05 else "INCONCLUSIVE")
(Path(__file__).resolve().parent.parent / "results" / "r89_termread.json").write_text(json.dumps(out, indent=1))
sample = random.Random(89).sample(hits, min(20, len(hits)))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r89_hits.json").write_text(json.dumps(sample, indent=1))
print(json.dumps(out, indent=1))
