"""r8 checks. usage: python -I r8_checks.py <sidecar_dir> <work_dir> <out.json>"""
import collections, json, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from rsi_sidecar import harness as H, model as M, labels as L
from rsi_sidecar.__main__ import turns_of
from rsi_sidecar.sources import Turn, collect

work = Path(sys.argv[2])
old = turns_of(work)
new = [Turn.from_json(l) for l in open(work / "r8/new_turns.jsonl")]
out = {}
out["old_agents"] = collections.Counter(t.agent for t in old).most_common(6)
out["old_started_max"] = max(t.started for t in old)
out["old_started_min_max_samples"] = [old[0].started, old[-1].started, new[0].started]
out["old_sid_sample"] = [old[0].sid, old[-1].sid]
out["new_sid_sample"] = [new[0].sid, new[-1].sid]
oldsids = {t.sid for t in old}
out["new_sids_in_old"] = len({t.sid for t in new} & oldsids)
d = H.load(work, old, L.load(work / "labels.json"))
test = [t for t, f in zip(d.turns, d.test) if f]
tsids = {t.sid for t in test}
out["test_turns"] = len(test)
out["new_sid_in_test"] = sum(t.sid in tsids for t in new)
tk_ask = {t.ask for t in test}
tk_next = {t.next for t in test}
out["new_ask_text_in_test"] = sum(t.ask in tk_ask for t in new)
out["new_next_text_in_test"] = sum(t.next in tk_next for t in new)
out["new_ask_text_in_test_next"] = sum(t.ask in tk_next for t in new)
# new vs old overlap on texts
oa = {(t.ask, t.next) for t in old}
out["new_pair_in_old"] = sum((t.ask, t.next) in oa for t in new)
vocab = set(M.tool_vocab(d.turns))
calls = [x for t in new for x in t.tools]
out["new_tool_calls"] = len(calls)
out["new_tool_in_vocab_share"] = float(np.mean([x in vocab for x in calls])) if calls else None
oc = [x for t in d.turns for x in t.tools]
out["old_tool_in_vocab_share"] = float(np.mean([x in vocab for x in oc]))
# profile counts of new turns: re-collect per profile
prof = {}
for p in ("poteto", "tek", "pc"):
    ts = collect([{"type": "hermes_state", "path": f"/Users/kvn/.hermes/profiles/{p}/state.db"}])
    ks = {t.key for t in new}
    prof[p] = sum(t.key in ks for t in ts)
out["new_by_profile_keys"] = prof
Path(sys.argv[3]).write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
