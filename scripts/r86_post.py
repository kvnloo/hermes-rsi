"""r86 POST HOC: what are the read_file rows the prereg script could not parse? Counts only. Read-only."""
import collections, datetime, json, sqlite3
from pathlib import Path

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
CUT = datetime.datetime(2026, 11, 24, tzinfo=datetime.timezone.utc).timestamp()
c, chars = collections.Counter(), collections.Counter()
for (content,) in db.execute(
        "select m.content from messages m join sessions s on s.id=m.session_id where s.started_at>=? and "
        "m.role='tool' and m.tool_name='read_file' and (m.active=1 or m.compacted=1) and "
        "coalesce(m._compressed_summary,0)=0 and m.content!=''", (CUT,)):
    try:
        d = json.JSONDecoder().raw_decode(content)[0]
        d["content"].split("\n")
        continue
    except Exception:
        try:
            d = json.JSONDecoder().raw_decode(content)[0]
            kind = "keys:" + ",".join(sorted(d))
        except Exception:
            kind = "not_json"
    low = content.lower()
    if "unchanged" in low or "already" in low or "dedup" in low:
        kind += "|unchanged_or_dedup_word"
    c[kind] += 1
    chars[kind] += len(content)
out = {"rows": dict(c.most_common()), "chars": dict(chars)}
(Path(__file__).resolve().parent.parent / "results" / "r86_post.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
