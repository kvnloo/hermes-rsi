import json, sqlite3, collections as C
T = [json.loads(l) for l in open('/Volumes/sandbox/tek/rsi-lab/work/p7/turns.jsonl')]
sids = sorted(set(t['sid'] for t in T))
out = dict(turns=len(T), sids=len(sids))
found = {}
kids = 0
kidcost = 0.0
Q = 'select model,source,coalesce(actual_cost_usd,estimated_cost_usd),input_tokens+output_tokens+cache_read_tokens+cache_write_tokens,parent_session_id from sessions where id=?'
for p in ['tek', 'poteto', 'pc']:
    d = sqlite3.connect('file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro' % p, uri=True)
    for s in sids:
        if s in found:
            continue
        r = d.execute(Q, (s,)).fetchone()
        if r:
            found[s] = (p,) + tuple(r)
            k = d.execute('select count(*),sum(coalesce(actual_cost_usd,estimated_cost_usd,0)) from sessions where parent_session_id=?', (s,)).fetchone()
            kids += k[0]
            kidcost += k[1] or 0
out['joined_sids'] = len(found)
out['costed'] = sum(1 for v in found.values() if v[3] is not None and v[3] > 0)
out['model_by_turn'] = C.Counter(str((found.get(t['sid']) or (0, 'none'))[1]) for t in T)
out['source_by_turn'] = C.Counter(str((found.get(t['sid']) or (0, 0, 'none'))[2]) for t in T)
out['profile_by_sid'] = C.Counter(v[0] for v in found.values())
out['child_sessions'] = kids
out['child_cost'] = kidcost
out['has_parent'] = sum(1 for v in found.values() if v[5])
lab = json.load(open('/Volumes/sandbox/tek/rsi-lab/work/p7/labels.json'))
out['n_labels'] = len(lab)
out['pos'] = sum(lab.values())
print(json.dumps(out, indent=1, default=str))
