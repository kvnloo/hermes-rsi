"""r19: do kanban approval timeouts match the operator smart_policy ESCALATE list (content escalation) or not (guardian noise / over-escalation)?
Read-only mechanism: tek config approvals.smart_policy (ESCALATE bullets: sudo, secrets, history rewrite, deletes outside agent paths,
service restarts, other-profile config edits, push to main/foreign remote, posting as Kevin, spending money, curl|sh). Guardian prompt
max_tokens=16; empty answer logs WARNING (r18: 0 hits), so empty-answer escalation is NOT the hidden path.
PREREG (regexes below are frozen in this commit BEFORE any number is printed; not tuned after):
 Population: tool=terminal, detector-flagged (detect_dangerous_command), ts <= toolfail_split 'until'; sources kanban (primary), subagent (ref).
 Arms: timeout (cls approval_timeout) vs flagged non-timeout (pass/other).
 M1 = share of kanban timeouts whose command matches >=1 ESCALATE regex. M0 = same share among flagged non-timeouts. Lift = M1/M0.
 M2 = share of kanban timeouts that match NO ESCALATE regex AND sit in an APPROVE-zone path (scratch/tmp/wt/kanban workspace)
      = "should have been auto-approved by the written policy".
 Verdicts: CONTENT (policy escalation) if M1>=0.5 and Lift>=3. OVER-ESCALATION/NOISE if M1<0.25 -> policy-text mismatch, proposal P8.
 Between: INCONCLUSIVE. Need >=30 kanban timeouts. Session-bootstrap 95% CI for M1 and Lift.
 python -I r19_run.py <work> [out.json]
"""
import json, re, sqlite3, sys, multiprocessing as mp
from collections import Counter
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from rsi_sidecar import toolfail as T
from tools.approval_detection import detect_dangerous_command as det

ESC = {
    "sudo": r"\bsudo\b",
    "secrets": r"(\.env\b|auth\.json|\btoken\b|keychain|security\s+(find|dump)|git\s+credential|Login Data|cookies|passd|Proton Pass|1password|\bop\s+(read|item)|bitwarden|\bbw\s|\.ssh/|authorized_keys|id_(rsa|ed25519)|bws[- ]get|api[_-]?key|password|secret)",
    "history_rewrite": r"filter-repo|filter-branch|\bbfg\b",
    "delete_outside": r"(rm\s+-\w*[rf]\w*\s+|find\b.*-delete|shutil\.rmtree)[^;&|]*(workspace/repos|~/mnt|/mnt/|backups?\b|~/models|restic|/Applications|\.git\b|/Users/|\$HOME|~/)",
    "service_restart": r"(launchctl\s+(load|unload|bootout|bootstrap|kickstart|enable|disable|stop|start|remove)|systemctl\s+(restart|stop|start|reload|enable|disable)|hermes\s+(gateway|dashboard|update))",
    "other_profile_cfg": r"(config\.yaml|SOUL\.md|memories?/|sandbox[_-]policy)",
    "push_main_force": r"git\s+push[^;&|]*(\bmain\b|\bmaster\b|staging|release|--force|-f\b)",
    "posting": r"(gh\s+(pr|issue)\s+(create|comment)|boardy\.py\s+send|sendmail|tweet|slack\.com/api|chat\.postMessage)",
    "spend": r"boat\s+(new|extend)",
    "curl_sh": r"(curl|wget)[^|;]*\|\s*(sudo\s+)?(ba|z)?sh",
}
ESC = {k: re.compile(v, re.I) for k, v in ESC.items()}
APPROVE_ZONE = re.compile(r"(/cache/scratch/|\$TMPDIR|/tmp/|workspace/sandbox/|workspace/wt/|\.hermes/kanban/workspaces/)")

work = Path(sys.argv[1])
H = Path.home() / ".hermes/profiles"
rows = []
for p in ("tek", "poteto", "pc"):
    db = str(H / p / "state.db")
    rs = T.extract(db, p)
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fa = {}
    for tcs, in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                fa[tc.get("id") or tc.get("call_id")] = f.get("arguments") or ""
        except Exception:
            pass
    for r in rs:
        r["full"] = fa.get(r["tcid"], r["args"])
    rows += rs
sp = json.loads((work / "toolfail_split.json").read_text())
rows = [r for r in rows if r["ts"] <= sp["until"] and r["source"] in ("kanban", "subagent") and r["tool"] == "terminal"]


def cmd(r):
    try:
        a = json.loads(r["full"])
        return a.get("command") if isinstance(a, dict) else None
    except Exception:
        return None


def _det(c):
    try:
        res = det(c)
    except Exception:
        return None
    return res[1] if res and res[0] else None


cmds = [cmd(r) for r in rows]
uniq = sorted({c for c in cmds if c})
with mp.get_context("fork").Pool(8) as pool:
    ds = dict(zip(uniq, pool.map(_det, uniq, chunksize=40)))
rng = np.random.default_rng(0)
out = {}
for src in ("kanban", "subagent"):
    fl = []
    for r, c in zip(rows, cmds):
        if r["source"] != src or not c or not ds.get(c):
            continue
        hit = [k for k, rx in ESC.items() if rx.search(c)]
        fl.append(dict(sid=r["sid"], to=r["cls"] == "approval_timeout", esc=bool(hit), hit=hit,
                       zone=bool(APPROVE_ZONE.search(c)), cmd=c))
    t = [x for x in fl if x["to"]]
    o = [x for x in fl if not x["to"]]
    print(f"== {src}: flagged {len(fl)} timeouts {len(t)} others {len(o)}")
    if not t:
        continue
    M1 = np.mean([x["esc"] for x in t]); M0 = np.mean([x["esc"] for x in o])
    M2 = np.mean([(not x["esc"]) and x["zone"] for x in t])
    sids = sorted({x["sid"] for x in fl})
    bys = {s: [x for x in fl if x["sid"] == s] for s in sids}
    bs = []
    for _ in range(2000):
        pick = [x for i in rng.choice(len(sids), len(sids)) for x in bys[sids[i]]]
        tt = [x["esc"] for x in pick if x["to"]]
        oo = [x["esc"] for x in pick if not x["to"]]
        if tt and oo and np.mean(oo) > 0:
            bs.append((np.mean(tt), np.mean(tt) / np.mean(oo)))
    bs = np.array(bs)

    def ci(a):
        return (round(float(np.percentile(a, 2.5)), 3), round(float(np.percentile(a, 97.5)), 3))
    lift = M1 / M0 if M0 else float("nan")
    print(f"M1 timeouts matching ESCALATE {M1:.3f} CI {ci(bs[:, 0])} | M0 non-timeouts {M0:.3f} | lift {lift:.2f} CI {ci(bs[:, 1])} | M2 zone-no-escalate {M2:.3f}")
    print("timeouts by ESCALATE bucket:", dict(Counter(k for x in t for k in x["hit"])))
    print("others by bucket:", dict(Counter(k for x in o for k in x["hit"])))
    out[src] = dict(n_to=len(t), n_other=len(o), M1=M1, M0=M0, M2=M2)
    print("sample unmatched timeouts:")
    for x in [x for x in t if not x["esc"]][:12]:
        print("  -", x["cmd"][:160].replace("\n", " "))
Path(sys.argv[2] if len(sys.argv) > 2 else "/dev/null").write_text(json.dumps(out, default=float))
