import re
ENV = re.compile(r'^(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)+')


def command(r):
    a = r["args"]
    m = re.search(r'"command"\s*:\s*"((?:[^"\\]|\\.)*)', a)
    c = m.group(1) if m else a
    return c.replace('\\n', '\n').replace('\\"', '"')


def head(r):
    if r["tool"] != "terminal":
        return "<" + r["tool"] + ">"
    c = command(r).strip()
    for _ in range(6):
        n = c
        n = re.sub(r'^cd\s+\S+\s*(?:&&|;)\s*', '', n)
        n = re.sub(r'^timeout\s+\S+\s+', '', n)
        n = ENV.sub('', n)
        n = re.sub(r'^(?:sudo|nohup|time|env)\s+', '', n)
        if n == c:
            break
        c = n
    t = c.split(None, 1)
    h = t[0] if t else "<empty>"
    return h.rsplit("/", 1)[-1][:30]
