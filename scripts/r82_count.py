exec(open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r82_lib.py").read())
print("fail pairs", len(fail), "ctrl pairs", len(ctrl))
print("fail sessions", len({p["sess"] for p in fail}), collections.Counter(p["sess"][0] for p in fail))
print("heads", collections.Counter(p["head"] for p in fail).most_common(8))
ctrl_heads = {p["head"] for p in ctrl}
print("fail pairs whose head has >=1 control", sum(p["head"] in ctrl_heads for p in fail))
