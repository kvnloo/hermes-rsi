# post hoc (after r75 numbers seen): is the low marker rate an instrument problem or a regime change?
import json, sqlite3, gzip, collections, datetime
W = "/Volumes/sandbox/tek/rsi-lab/work/failures/"
fresh = [json.loads(l) for l in gzip.open(W + "r73_rows.jsonl.gz", "rt")]
ts = [float(r["ts"]) for r in fresh]
lo, hi = min(ts), max(ts)
out = {"window": [datetime.datetime.utcfromtimestamp(lo).isoformat(), datetime.datetime.utcfromtimestamp(hi).isoformat()]}
byprof = collections.Counter(r["profile"] for r in fresh if r["tool"] == "terminal")
out["fresh_terminal_by_profile"] = dict(byprof)
day = collections.defaultdict(lambda: [0, 0])
for prof in ["tek", "poteto", "pc"]:
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    n = k = bad = sub = 0
    for t, content in c.execute("select timestamp, content from messages where role='tool' and tool_name='terminal' and active=1 and timestamp between ? and ?", (lo, hi)):
        n += 1
        has_sub = '"approval":' in (content or "")
        sub += has_sub
        try:
            j = json.loads(content)
            k += isinstance(j, dict) and "approval" in j
            if not isinstance(j, dict):
                bad += 1
        except Exception:
            bad += 1
    out["direct_" + prof] = dict(terminal_results_in_window=n, marker=int(k), substring=int(sub), parse_bad=bad)
    for t, content in c.execute("select timestamp, content from messages where role='tool' and tool_name='terminal' and active=1 and timestamp > ?", (hi - 7 * 86400,)):
        d = datetime.datetime.utcfromtimestamp(t).strftime("%m-%d")
        day[(prof, d)][1] += 1
        day[(prof, d)][0] += '"approval":' in (content or "")
out["marker_by_profile_day_last7"] = {"%s %s" % k: v for k, v in sorted(day.items())}
Path = __import__("pathlib").Path
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r75_post.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
