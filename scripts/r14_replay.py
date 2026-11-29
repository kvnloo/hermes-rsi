"""r14: plumbing replay of the P1 patch.
usage: python -I r14_replay.py <repo_root> <work_dir> <poteto_state.db> <out_dir>
Drives the real on_pre_verify hook (old = git HEAD, new = working tree) with a stubbed plugin_storage and sidecar."""
import importlib.util, json, sqlite3, statistics, subprocess, sys, time, types
from pathlib import Path

root, work, state, out = map(Path, sys.argv[1:5])
out.mkdir(exist_ok=True)
sys.path.insert(0, str(root / "sidecar"))
from rsi_sidecar.sources import HumanFilter


def load(name, src_text, db):
    ps = types.ModuleType("plugins.plugin_storage")
    ps.plugin_db = lambda _n: sqlite3.connect(db)
    ps.plugin_data_dir = lambda _n: out
    sys.modules["plugins"], sys.modules["plugins.plugin_storage"] = types.ModuleType("plugins"), ps
    f = out / (name + ".py")
    f.write_text(src_text)
    spec = importlib.util.spec_from_file_location(name, f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


new_src = (root / "__init__.py").read_text()
old_src = subprocess.run(["git", "-C", str(root), "show", "HEAD:__init__.py"], capture_output=True, text=True, check=True).stdout
dec = sqlite3.connect(work / "data.db")
st = sqlite3.connect("file:" + str(state) + "?mode=ro&immutable=1", uri=True)
rows = dec.execute("select session_id,ts,arm,fired,version,p,mode,quotes,guidance,n_changed,platform,model,"
                   "reply_tail,evidence,evidence_present from decisions order by ts").fetchall()


class Ctx:
    def get_config(self, k, default=None):
        return {"treat_fraction": 0.5, "enabled": True, "quotes": 2}.get(k, default)


def run(mod):
    hook = mod.make_pre_verify(Ctx())
    lat = []
    for sid, ts, arm, fired, ver, p, mode, q, g, nch, plat, mdl, tail, kind, have in rows:
        pred = {"version": ver, "p": p, "mode": mode, "quotes": json.loads(q), "guidance": g, "evidence": kind}
        mod._ask_sidecar = lambda req, pred=pred: dict(pred)
        ev_tool = sorted(mod.EVIDENCE_TOOLS.get(kind, mod.EVIDENCE_TOOLS["run"]))[0]
        s = mod._session(sid)
        s.ask, s.tools = "replay", ["patch"] + ([ev_tool] if have else [])
        t0 = time.perf_counter()
        res = hook(session_id=sid, attempt=0, final_response=tail or "", changed_paths=["x"] * nch, platform=plat, model=mdl)
        lat.append(time.perf_counter() - t0)
        if res:  # simulate Hermes continuing after the nudge: real post-decision tool names, then a re-fire
            post = [t for (t,) in st.execute("select tool_name from messages where session_id=? and role='tool' and timestamp>? "
                                             "order by timestamp", (sid, ts))][:8] or ["read_file"]
            s.tools += post
            hook(session_id=sid, attempt=1, final_response="final after nudge " + sid, changed_paths=["x"], platform=plat, model=mdl)
    return lat


dbs = {n: out / (n + ".db") for n in ("old", "new")}
for p in dbs.values():
    p.unlink(missing_ok=True)
lat_old = run(load("old_hook", old_src, str(dbs["old"])))
lat_new = run(load("new_hook", new_src, str(dbs["new"])))
o, n = sqlite3.connect(dbs["old"]), sqlite3.connect(dbs["new"])
q = ("select session_id,arm,fired,version,p,mode,quotes,guidance,n_changed,platform,model,reply_tail,evidence,"
     "evidence_present from decisions order by rowid")
same_cols = [tuple(x) for x in o.execute(q)] == [tuple(x) for x in n.execute(q)]
chk = load("chk", new_src, str(out / "chk.db"))
arm_logged = all(chk.arm_of(r[0], 0.5) == r[2] for r in rows)
arm_new_vs_log = [x[0] for x in n.execute("select arm from decisions order by rowid")] == [r[2] for r in rows]
fired_new = n.execute("select count(*) from decisions where fired=1").fetchone()[0]
readable = n.execute("""select count(*) from decisions d where d.fired=1
  and exists (select 1 from decision_events e where e.session_id=d.session_id and e.kind='nudge' and e.nudge_text<>'' and e.reply_tail<>'')
  and exists (select 1 from decision_events r where r.session_id=d.session_id and r.kind='refire' and r.tools_after<>'[]'
              and r.reply_tail<>'' and r.evidence_present_after is not null)""").fetchone()[0]
old_has = o.execute("select count(*) from sqlite_master where name='decision_events'").fetchone()[0]
human = HumanFilter(t for (t,) in st.execute("select substr(content,1,200) from messages where role='user'"))
units, seen = [], {}
for r in rows:
    sid, ts, arm, have = r[0], r[1], r[2], r[14]
    if have != 0 or ts - seen.get(sid, -1e9) < 60:
        continue
    seen[sid] = ts
    msgs = [t for t, c in st.execute("select timestamp, content from messages where session_id=? and role='user' and timestamp>? "
                                     "order by timestamp", (sid, ts)) if human(c or "")]
    units.append((arm, int(bool(msgs))))


def p95(x):
    return round(sorted(x)[int(.95 * len(x))] * 1000, 3)


res = dict(decisions=len(rows), decision_columns_identical_old_vs_new=same_cols, arm_function_matches_log=arm_logged,
           arm_new_table_matches_log=arm_new_vs_log, fired_decisions=fired_new, readable_fired=readable,
           readable_share=round(readable / fired_new, 3) if fired_new else None, old_hook_events_table=old_has,
           old_hook_refire_rows=0, units=len(units), units_by_arm={a: sum(u[0] == a for u in units) for a in ("treat", "control")},
           units_with_next_human=sum(u[1] for u in units), units_censored=sum(1 - u[1] for u in units),
           hook_ms_p50_old_new=[round(statistics.median(lat_old) * 1000, 3), round(statistics.median(lat_new) * 1000, 3)],
           hook_ms_p95_old_new=[p95(lat_old), p95(lat_new)])
(out / "r14_replay.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
