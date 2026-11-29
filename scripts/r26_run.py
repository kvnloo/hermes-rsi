import gzip, json, random, collections
W = "/Volumes/sandbox/tek/rsi-lab/work/failures/"
sp = json.load(open(W + "toolfail_split.json"))


def load(fn):
    return [json.loads(l) for l in gzip.open(W + fn, "rt")]


test = [r for r in load("toolfail_rows.jsonl.gz") if r["started"] >= sp["cutoff"] and r["ts"] <= sp["until"]]
new = load("r23_rows.jsonl.gz")
SLOW = ("approval_timeout", "tool_timeout")


def agg(rows, pred):
    d = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = (r["profile"], r["sid"])
        d[k][0] += 1
        d[k][1] += pred(r)
    return list(d.values())


def rate(cl):
    return sum(c[1] for c in cl), sum(c[0] for c in cl)


def slow(r):
    return r["cls"] in SLOW


A, B = agg(test, slow), agg(new, slow)
ha, na = rate(A)
hb, nb = rate(B)
print("gate test slow", ha, "new slow", hb, "bar 30 each ->", "PASS" if min(ha, hb) >= 30 else "FAIL")
if min(ha, hb) >= 30:
    rnd = random.Random(0)
    rs = []
    for _ in range(2000):
        sa = [A[rnd.randrange(len(A))] for _ in A]
        sb = [B[rnd.randrange(len(B))] for _ in B]
        x1, x2 = rate(sa), rate(sb)
        if x1[0]:
            rs.append((x2[0] / x2[1]) / (x1[0] / x1[1]))
    rs.sort()
    r = (hb / nb) / (ha / na)
    print("TEST %d/%d = %.2f per 1000 | NEW %d/%d = %.2f per 1000 | ratio %.3f CI %.3f..%.3f"
          % (ha, na, 1000 * ha / na, hb, nb, 1000 * hb / nb, r, rs[50], rs[1949]))
    print("sessions test", len(A), "new", len(B))
    for cls in sorted({r["cls"] for r in test + new if r["cls"]}):
        x = rate(agg(test, lambda r, c=cls: r["cls"] == c))
        y = rate(agg(new, lambda r, c=cls: r["cls"] == c))
        print("%-20s test %4d (%.2f/1000)  new %4d (%.2f/1000)" % (cls, x[0], 1000 * x[0] / x[1], y[0], 1000 * y[0] / y[1]))
    for src in ("kanban", "subagent", "cron", "oneshot", "gui", "tui"):
        f = lambda r, s=src: r["cls"] == "approval_timeout" and r["source"] == s
        x, y = rate(agg(test, f)), rate(agg(new, f))
        print("approval_timeout", src, "test", x[0], "new", y[0])
    print("rows test", len(test), "new", len(new))
