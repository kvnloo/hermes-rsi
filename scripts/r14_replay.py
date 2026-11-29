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
old_src = subprocess.run(["git", "-C", str(root), "show", "5ede755:__init__.py"], capture_output=True, text=True, check=True).stdout
dec = sqlite3.connect(work / "data.db")
st = sqlite3.connect("file:" + str(state) + "?mode=ro&immutable=1", uri=True)
rows = dec.execute("select session_id,ts,arm,fired,version,p,mode,quotes,guidance,n_changed,platform,model,"
                   "reply_tail,evidence,evidence_present from decisions order by ts").fetchall()


FALLBACK = [0]


class Ctx:
    def get_config(self, k, default=None):
        return {"treat_fraction": 0.5, "enabled": True, "quotes": 2}.get(k, default)


def run(mod, between=False):
    hook = mod.make_pre_verify(Ctx())
    lat = []
    for sid, ts, arm, fired, ver, p, mode, q, g, nch, plat, mdl, tail, kind, have in rows:
        pred = {"version": ver, "p": p, "mode": mode, "quotes": json.loads(q), "guidance": g, "evidence": kind}
        mod._ask_sidecar = lambda req, pred=pred: dict(pred)
        ev_tool = sorted(mod.EVIDENCE_TOOLS.get(kind, mod.EVIDENCE_TOOLS["run"]))[0]
        s = mod._session(sid)
        s.ask, s.tools = "replay", ["patch"] + ([ev_tool] if have else [])
        if hasattr(s, "nudge_at"):
            s.nudge_at = None
        t0 = time.perf_counter()
        res = hook(session_id=sid, attempt=0, final_response=tail or "", changed_paths=["x"] * nch, platform=plat, model=mdl)
        lat.append(time.perf_counter() - t0)
        if res:  # simulate Hermes continuing after the nudge: real post-decision tool names, then a re-fire
            post = [t for (t,) in st.execute("select tool_name from messages where session_id=? and role='tool' and timestamp>? "
                                             "order by timestamp", (sid, ts))][:8]
            FALLBACK[0] += (not post)
            if between and hasattr(mod, "_log_event"):  # ordering B: Hermes runs pre_llm_call again with the nudge text before the re-fire
                tl = list(s.tools); mod.on_pre_llm_call(session_id=sid, user_message=res["message"]); s.tools = tl
            s.tools += post
            hook(session_id=sid, attempt=1, final_response="final after nudge " + sid, changed_paths=["x"], platform=plat, model=mdl)
    return lat


import shutil
def fresh(n):
    d = out / (n + ".db"); d.unlink(missing_ok=True); return d

def readable_count(db):
    c = sqlite3.connect(db)
    return c.execute("""select count(*) from decisions d where d.fired=1
      and exists (select 1 from decision_events e where e.session_id=d.session_id and e.decision_ts=d.ts and e.kind='nudge' and e.nudge_text<>'' and e.reply_tail<>'')
      and exists (select 1 from decision_events r where r.session_id=d.session_id and r.decision_ts=d.ts and r.kind='refire'
                  and r.reply_tail<>'' and r.evidence_present_after is not null and r.tools_after is not null)""").fetchone()[0]

old_db, newA, newB = fresh("old"), fresh("newA"), fresh("newB")
run(load("old_w", old_src, str(fresh("old_w"))))                      # warm-up pass
run(load("new_w", new_src, str(fresh("new_w"))))
lat_new = run(load("new_hook", new_src, str(newA)))                     # new first: old cannot look faster from caching
lat_old = run(load("old_hook", old_src, str(old_db)))
run(load("new_hookB", new_src, str(newB)), between=True)                # ordering B
o, n = sqlite3.connect(old_db), sqlite3.connect(newA)
q = ("select session_id,ts,arm,fired,version,p,mode,quotes,guidance,n_changed,platform,model,reply_tail,evidence,"
     "evidence_present from decisions order by rowid")
qs = q.replace("ts,", "")
same_cols = [tuple(x) for x in o.execute(qs)] == [tuple(x) for x in n.execute(qs)]
chk = load("chk", new_src, str(fresh("chk")))
arm_logged = all(chk.arm_of(r[0], 0.5) == r[2] for r in rows)
fired_new = n.execute("select count(*) from decisions where fired=1").fetchone()[0]
old_has = o.execute("select count(*) from sqlite_master where name='decision_events'").fetchone()[0]
# migration: patched hook against a copy of the existing work data.db
mig = out / "mig.db"; shutil.copy(work / "data.db", mig)
lm = load("mig_hook", new_src, str(mig)); lm._db().close()
mc = sqlite3.connect(mig)
mig_res = dict(rows_kept=mc.execute("select count(*) from decisions").fetchone()[0],
               events_table=mc.execute("select count(*) from sqlite_master where name='decision_events'").fetchone()[0])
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
           fired_decisions=fired_new, readable_fired_orderA=readable_count(newA), readable_fired_orderB_prellm_between=readable_count(newB),
           old_hook_events_table=old_has, replay_fired_with_no_post_tools_in_state=FALLBACK[0] // 3, migration_on_copy=mig_res,
           units=len(units), units_by_arm={a: sum(u[0] == a for u in units) for a in ("treat", "control")},
           units_with_next_human=sum(u[1] for u in units), units_censored=sum(1 - u[1] for u in units),
           hook_ms_p50_new_old_warm=[round(statistics.median(lat_new) * 1000, 3), round(statistics.median(lat_old) * 1000, 3)],
           hook_ms_p95_new_old_warm=[p95(lat_new), p95(lat_old)])
(out / "r14_replay.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
