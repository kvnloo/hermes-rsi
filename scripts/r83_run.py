"""r83 PREREG (committed before any number). tek state.db read-only, descriptive, outside harness.json, tek proposal only.
Already seen (so NOT tests here): r82 63/69 red->first-PASS pairs use the same runner; 15 pairs hand-read (seed 82), mostly same target.
Data: r79 anchored rows, parser v2.1 unchanged (imported from r82_run.py source), call ts <= CUT = r82 result commit 9f55d9c time.
Unit = red-first session (first v2.1 label FAIL, which is the first anchored call); red = that call.
TARGET KEY = (canonical runner, dir, target set). runner: pytest|unittest|vitest|jest|npm test(npm/yarn/pnpm)|go test|cargo test|make test.
dir = path of the last 'cd X' in the stripped command prefix, else terminal 'workdir' arg, else 'none' (persistent shell cwd unseen: limitation).
Segment = head(cmd) cut at first && || ; | > < newline (and a trailing fd digit). Targets = non-flag tokens after the runner (and after
a leading vitest/jest 'run'); flags dropped, values of -k -m -p -o -c -n --timeout --tb --maxfail --deselect --ignore -W dropped;
token cut at '::'; leading './' and trailing '/' removed.
NARROWED = the later call has '::' or -k that the red lacks (same runner+dir+targets), or its targets are dotted children of the red's.
OUTCOME per red session over LATER assistant messages (assistant mid > red's), first category that has any PASS, in this order:
 same (equal key, not narrowed) / narrower / other (any other later PASS) / none.
PRIMARY: share same (bootstrap over sessions, 2000, seed 83). Gap = anchored calls and minutes from red to first same PASS.
BARS: (1) red-first >=40; (2) 0.1 < share same < 0.9; (3) hand-check 20 pairs (seed 83; pair = red + the PASS that decided its category;
the sessions of the 15 r82-read pairs excluded) with <=2 wrong matcher categories (single rater: commands plus output tails).
Separate, not a KEEP bar: share of same greens with gap >=2 anchored calls >=0.25, else the usable target is the binary outcome, not turns;
report minutes quartiles. Censoring: for non-same sessions report assistant messages after the session's last FAIL (share with <=2).
Also report non-same sessions with a later UNPARSED same-key call (upper bound), and data.db decisions/fired count (immutable read).
EXIT: all of (1)-(3) pass => KEEP: PROPOSALS.md entry defining the tek metric; r84 tests the label's join to extracted tek turns.
Any miss => DROP. No matcher v2."""
import sqlite3, json, re, random, collections, hashlib

SRC = open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r82_run.py").read()
exec(SRC[SRC.index("db = sqlite3.connect"):SRC.index("half = lambda")])  # db, regexes, head, v1, v2, decode
CUT = float(__import__("sys").argv[1])
VALF = {"-k", "-m", "-p", "-o", "-c", "-n", "--timeout", "--tb", "--maxfail", "--deselect", "--ignore", "-W"}

calls = {}
for sid, mid, ts, tc in db.execute("select session_id, id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and timestamp<=?", (CUT,)):
    try:
        lst = json.loads(tc)
    except Exception:
        continue
    for c in (lst if isinstance(lst, list) else []):
        f = c.get("function", {}) if isinstance(c, dict) else {}
        if f.get("name") != "terminal":
            continue
        try:
            a = json.loads(f.get("arguments") or "{}")
        except Exception:
            continue
        cmd = a.get("command") or ""
        if RX.search(cmd):
            calls[(sid, c.get("id"))] = (cmd, ts, mid, a.get("workdir"))
B = []
for sid, mid, cid, content in db.execute("select session_id, id, tool_call_id, content from messages where role='tool' and tool_name='terminal'"):
    k = (sid, cid)
    if k not in calls or not ANCH.match(head(calls[k][0])):
        continue
    cmd, ts, amid, wd = calls[k]
    o = decode(content)
    B.append(dict(sid=sid, ts=ts, mid=mid, amid=amid, wd=wd, cmd=cmd, h=head(cmd), o=o, lab=v2(o, True)))
sess = collections.defaultdict(list)
for r in sorted(B, key=lambda r: (r["ts"], r["mid"])):
    sess[r["sid"]].append(r)


def key(r):
    h = r["h"]
    seg = re.split(r"&&|\|\||;|\||>|<|\n", h)[0]
    seg = re.sub(r"\s\d&?$", " ", seg)
    t = seg.split()
    first = t[0].split("/")[-1]
    if first in ("npm", "yarn", "pnpm"):
        run, rest = "npm test", t[(3 if len(t) > 1 and t[1] == "run" else 2):]
    elif first in ("go", "cargo", "make"):
        run, rest = first + " test", t[2:]
    elif first == "npx":
        run, rest = t[1], t[2:]
    else:
        run, rest = first, t[1:]
    if run in ("vitest", "jest") and rest[:1] == ["run"]:
        rest = rest[1:]
    tg, narrow, skip = set(), set(), False
    for x in rest:
        if skip:
            skip = False
            continue
        if x.startswith("-"):
            if x == "-k":
                narrow.add("-k")
            skip = x in VALF
            continue
        x = x.strip("\"'")
        if "::" in x:
            narrow.add("::")
        x = x.split("::")[0]
        x = x[2:] if x.startswith("./") else x
        tg.add(x.rstrip("/") or x)
    c = r["cmd"].strip()
    prefix = c[: max(c.find(h), 0)]
    cds = re.findall(r"\bcd\s+(\S+?)\s*(?:&&|;|\n|$)", prefix)
    d = (cds[-1] if cds else (r["wd"] or "none")).strip("\"'").rstrip("/")
    return run, d, frozenset(tg), frozenset(narrow)


def cat(a, b):
    ka, kb = key(a), key(b)
    if ka[:2] != kb[:2]:
        return "other"
    if ka[2] == kb[2]:
        return "narrower" if kb[3] - ka[3] else "same"
    if ka[2] and kb[2] and all(any(y.startswith(x + ".") for x in ka[2]) for y in kb[2]):
        return "narrower"
    return "other"


amsg = collections.defaultdict(list)
for sid, ts in db.execute("select session_id, timestamp from messages where role='assistant' and timestamp<=?", (CUT,)):
    amsg[sid].append(ts)
R, p82 = [], []
for s, L in sess.items():
    if L[0]["lab"] != "FAIL":
        continue
    red = L[0]
    if any(r["lab"] == "PASS" for r in L[1:]):
        p82.append(s)
    later = [(j, r) for j, r in enumerate(L) if r["amid"] > red["amid"]]
    P = [(j, r, cat(red, r)) for j, r in later if r["lab"] == "PASS"]
    out, pick = "none", None
    for c in ("same", "narrower", "other"):
        m = [x for x in P if x[2] == c]
        if m:
            out, pick = c, m[0]
            break
    lastfail = max(r["ts"] for r in L if r["lab"] == "FAIL")
    R.append(dict(sid=s, out=out, red=red, g=pick[1] if pick else None, gap=pick[0] if pick else None,
                  after=sum(t > lastfail for t in amsg[s]),
                  unp_same=any(r["lab"] == "UNPARSED" and cat(red, r) == "same" for j, r in later)))
n = len(R)
cnt = collections.Counter(r["out"] for r in R)
random.seed(83)
bs = sorted(sum(random.choice(R)["out"] == "same" for _ in R) / n for _ in range(2000))
S = [r for r in R if r["out"] == "same"]
gaps = [r["gap"] for r in S]
mins = sorted((r["g"]["ts"] - r["red"]["ts"]) / 60 for r in S)
q = lambda p: round(mins[int(p * (len(mins) - 1))], 2) if mins else None
ns = [r for r in R if r["out"] != "same"]
random.seed(82)  # reproduce r82_post sample (same session order, same cut) and exclude it
ex = set(random.sample(p82, 15))
pool = [r for r in R if r["g"] is not None and r["sid"] not in ex]
random.seed(83)
hc = random.sample(pool, min(20, len(pool)))
d = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
res = dict(cut=CUT, rows=len(B), sessions=len(sess), p82_pairs=len(p82), red_first=n, counts=dict(cnt), share_same=round(cnt["same"] / n, 3),
           ci=[round(bs[50], 3), round(bs[1949], 3)], gap_ge2_share=round(sum(g >= 2 for g in gaps) / len(gaps), 3) if gaps else None,
           gap_hist=dict(sorted(collections.Counter(gaps).items())), minutes_q25_50_75=[q(.25), q(.5), q(.75)],
           nonsame_n=len(ns), nonsame_after_le2=sum(r["after"] <= 2 for r in ns),
           none_after_le2=sum(r["after"] <= 2 for r in R if r["out"] == "none"),
           unp_same_no_same=sum(r["unp_same"] for r in ns), pool=len(pool),
           decisions_rows_fired_firedsessions=d.execute("select count(*), sum(fired), count(distinct case when fired=1 then session_id end) from decisions").fetchone())
res["handcheck"] = [dict(cat=r["out"], gap=r["gap"], red_key=str(key(r["red"])), g_key=str(key(r["g"])),
                         red=r["red"]["cmd"][:300], green=r["g"]["cmd"][:300], red_tail=r["red"]["o"][-200:], g_tail=r["g"]["o"][-160:]) for r in hc]
json.dump(res, open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r83_out.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "handcheck"}))
