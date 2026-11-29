import sys
sys.argv=[sys.argv[0],"/Volumes/sandbox/tek/rsi-lab/work/velocity","/dev/null"]
exec(open(__file__.replace("r26_check","r26_t3_struct")).read().split("itr, ite")[0])
print("nan ts frac", float(np.mean([ts(t.started)!=ts(t.started) for t in d.turns])))
print("col std", np.round(xs.std(0),3).tolist())
print("agents", agents)
