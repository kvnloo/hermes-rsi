import gzip, json
W = "/Volumes/sandbox/tek/rsi-lab/work/failures/"
r = [json.loads(l) for l in gzip.open(W + "toolfail_rows.jsonl.gz", "rt")]
print(len(r))
for x in (r[0], next(x for x in r if x["cls"])):
    print({k: str(v)[:50] for k, v in x.items()})
