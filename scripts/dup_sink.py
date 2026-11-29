"""Round 2: share of tool-result tokens that are byte-identical repeats of an earlier call (same session, tool, args).
Read-only on state.db. Tokens ~ len(content)/4 (messages.token_count is NULL on tool rows).
usage: dup_sink.py DB OUT.json CUT_EPOCH"""
import sqlite3, sys, json, hashlib, re, collections, bisect, random

db, out, cut = sys.argv[1], sys.argv[2], float(sys.argv[3])
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
POLL = re.compile(r"status|wait|poll|process|check|sleep|list|tail|watch|health|ps\b|get_|read_state|inbox|queue", re.I)


def norm(a):
    try:
        return json.dumps(json.loads(a), sort_keys=True)
    except Exception:
        return a or ""


sess = con.execute("select id,source,model,started_at from sessions").fetchall()
agg = collections.defaultdict(collections.Counter)
top = collections.Counter()
samples = []
for sid, src, model, st in sess:
    split = "after" if st >= cut else "before"
    fam = "opus" if model and "opus" in model.lower() else "other"
    calls = {}
    seen = set()
    seen_args = set()
    rows = con.execute(
        "select role,content,tool_calls,tool_call_id,tool_name,_compressed_summary from messages "
        "where session_id=? and (active=1 or compacted=1) order by id", (sid,)).fetchall()
    assist_idx = [i for i, r in enumerate(rows) if r[0] == "assistant"]
    for i, (role, content, tcs, tcid, tname, summ) in enumerate(rows):
        if role == "assistant" and tcs:
            try:
                for c in json.loads(tcs):
                    f = c.get("function", {})
                    calls[c.get("id") or c.get("call_id")] = (f.get("name"), norm(f.get("arguments")))
            except Exception:
                pass
        elif role == "tool" and content and not summ:
            name, args = calls.get(tcid, (tname, ""))
            ch = len(content)
            key = (name, args, hashlib.sha1(content.encode()).hexdigest())
            poll = bool(POLL.search((name or "") + " " + args[:300]))
            a = agg[(split, src, fam)]
            a["tool_chars"] += ch
            a["n"] += 1
            if key in seen:
                a["dup_chars"] += ch
                a["dup_n"] += 1
                later = len(assist_idx) - bisect.bisect_right(assist_idx, i)
                a["carry_upper_chars"] += ch * later
                if poll:
                    a["dup_poll_chars"] += ch
                else:
                    a["dup_nonpoll_chars"] += ch
                    a["carry_upper_nonpoll_chars"] += ch * later
                top[(name, args[:100], key[2][:8])] += ch
                if split == "after":
                    samples.append((src, name, args[:120], ch, sid))
            ak = (name, args)
            if ak in seen_args:
                a["sameargs_chars"] += ch
                a["sameargs_n"] += 1
                if not poll:
                    a["sameargs_nonpoll_chars"] += ch
            seen_args.add(ak)
            seen.add(key)
res = {}
for (split, src, fam), a in agg.items():
    r = dict(a)
    r["dup_share"] = a["dup_chars"] / max(1, a["tool_chars"])
    r["dup_nonpoll_share"] = a["dup_nonpoll_chars"] / max(1, a["tool_chars"])
    res[f"{split}|{src}|{fam}"] = r
random.seed(0)
json.dump({"cut": cut, "agg": res, "top": [[list(k), v] for k, v in top.most_common(10)],
           "samples": random.sample(samples, min(12, len(samples)))}, open(out, "w"), indent=1)
