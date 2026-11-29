"""rsi: an RSI-Anything stop gate for Hermes.

Loop: Learn (sidecar `train` on your transcripts) -> Predict (JEPA world model predicts
your next message's latent at the stop gate) -> Select (quote the closest past
corrections and the evidence they demand) -> Evaluate (your actual next message) ->
Retain (a new model replaces the old only if it does not regress on the frozen split).

This module is stdlib-only. Torch lives in a sidecar venv under the plugin data dir
and serves predictions over a unix socket, so a missing or cold sidecar degrades to
"no nudge", never to a broken turn.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)

PLUGIN_DIR = Path(__file__).resolve().parent
SIDECAR_SRC = PLUGIN_DIR / "sidecar"
SIDECAR_TIMEOUT_S = 5.0
SPAWN_COOLDOWN_S = 60.0
DEPS = ["numpy>=1.26,<3", "scikit-learn>=1.5,<2", "torch>=2.4,<3", "sentence-transformers>=3,<6",
        "jepa-anything-core @ git+https://github.com/Gen-Verse/JEPA-Anything.git#subdirectory=jepa-anything-core"]


def _work() -> Path:
    from plugins.plugin_storage import plugin_data_dir
    return plugin_data_dir("rsi")


def _python() -> Path:
    return _work() / "venv" / "bin" / "python"


# ---- per-session observation -------------------------------------------------

class _Session:
    __slots__ = ("ask", "history", "tools", "nudge_at", "nudge_kind", "nudge_ts")

    def __init__(self):
        self.ask, self.history, self.tools = "", [], []
        self.nudge_at, self.nudge_kind, self.nudge_ts = None, "", None  # len(tools) when the nudge fired; evidence kind it asked for


_sessions: dict[str, _Session] = {}
_lock = threading.Lock()


def _session(sid: str) -> _Session:
    with _lock:
        return _sessions.setdefault(sid, _Session())


def _text(message) -> str:
    if isinstance(message, str):
        return message
    if isinstance(message, list):  # multimodal parts
        return " ".join(p.get("text", "") for p in message if isinstance(p, dict))
    return ""


def on_pre_llm_call(session_id: str = "", user_message="", **kwargs):
    s = _session(session_id)
    with _lock:
        if s.ask:
            s.history.append(s.ask)
        s.ask, s.tools = _text(user_message)[:1500], []
        s.nudge_at = None
    return None


def on_post_tool_call(tool_name: str = "", session_id: str = "", **kwargs):
    if session_id:
        s = _session(session_id)
        with _lock:
            s.tools.append(tool_name)


# ---- sidecar client ------------------------------------------------------------

_last_spawn = 0.0


def _ask_sidecar(req: dict) -> dict | None:
    sock = _work() / "sidecar.sock"
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.settimeout(SIDECAR_TIMEOUT_S)
            c.connect(str(sock))
            c.sendall((json.dumps(req) + "\n").encode())
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = c.recv(65536)
                if not chunk:
                    break
                buf += chunk
        resp = json.loads(buf or b"{}")
        return resp if resp.get("ok") else None
    except (OSError, ValueError):
        _spawn_sidecar()
        return None


def _spawn_sidecar() -> None:
    """Start the sidecar in the background; at most once a minute, only when a model exists."""
    global _last_spawn
    work = _work()
    if time.time() - _last_spawn < SPAWN_COOLDOWN_S or not _python().exists() or not (work / "current.json").exists():
        return
    _last_spawn = time.time()
    log = open(work / "sidecar.log", "ab")
    subprocess.Popen([str(_python()), "-m", "rsi_sidecar", "serve", "--work", str(work)], cwd=SIDECAR_SRC,
                     stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)


def on_session_start(**kwargs):
    threading.Thread(target=_ask_sidecar, args=({"op": "ping"},), daemon=True).start()


# ---- the stop gate ---------------------------------------------------------------

MUTATION_TOOLS = {"patch", "write_file"}
EVIDENCE_TOOLS = {  # tools whose call counts as having looked, per evidence kind of the predicted failure mode
    "run": {"terminal", "execute_code", "process_manage"},
    "visual": {"vision_analyze", "computer_use"},
    "lookup": {"read_file", "search_files", "session_search", "web_search", "web_extract", "terminal"},
}


def evidence_present(tools: list[str], kind: str) -> bool:
    """Did the turn call a tool of the needed kind after its last file edit?"""
    last_edit = max((i for i, t in enumerate(tools) if t in MUTATION_TOOLS), default=-1)
    wanted = EVIDENCE_TOOLS.get(kind, EVIDENCE_TOOLS["run"])
    return any(t in wanted or (kind == "visual" and t.startswith("browser")) for t in tools[last_edit + 1:])


def arm_of(session_id: str, treat_fraction: float) -> str:
    """Stable per-session assignment, so one session never mixes arms."""
    bucket = int(hashlib.sha256(session_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "treat" if bucket < treat_fraction else "control"


def nudge_text(pred: dict) -> str:
    quotes = "\n".join(f'- "{q.strip()[:220]}"' for q in pred["quotes"])
    return ("[rsi] Before you stop, a private check. After turns like this one, the user has come back with:\n"
            f"{quotes}\n"
            f"Check (skip parts that do not apply to this task): {pred['guidance']}\n"
            "Do the check with tools; do not describe it. If it finds a problem, fix it. Then send the reply you "
            "were about to send, in the length and format the user asked for, adding at most one line of evidence.")


def _db():
    from plugins.plugin_storage import plugin_db
    conn = plugin_db("rsi")
    conn.execute("""CREATE TABLE IF NOT EXISTS decisions (
        session_id TEXT, ts REAL, arm TEXT, fired INTEGER, version TEXT, p REAL, mode INTEGER,
        quotes TEXT, guidance TEXT, n_changed INTEGER, platform TEXT, model TEXT, reply_tail TEXT,
        evidence TEXT, evidence_present INTEGER)""")
    # Outcome events (P1): re-fires after a nudge, the nudge text shown. Separate table so `decisions` is unchanged.
    conn.execute("""CREATE TABLE IF NOT EXISTS decision_events (
        session_id TEXT, ts REAL, attempt INTEGER, kind TEXT, nudge_text TEXT, tools_after TEXT,
        evidence_present_after INTEGER, reply_tail TEXT, decision_ts REAL)""")
    return conn


def _log_event(session_id, attempt, kind, nudge="", tools_after=(), have_after=None, reply="", decision_ts=None):
    try:
        with _db() as conn:
            conn.execute("INSERT INTO decision_events VALUES (?,?,?,?,?,?,?,?,?)",
                         (session_id, time.time(), attempt, kind, nudge, json.dumps(list(tools_after)),
                          None if have_after is None else int(have_after), reply[-300:], decision_ts))
    except Exception:
        logger.debug("rsi: event log failed", exc_info=True)


def make_pre_verify(ctx):
    def on_pre_verify(session_id: str = "", attempt: int = 0, final_response: str = "",
                      changed_paths=None, platform: str = "", model: str = "", **kwargs):
        if attempt and session_id:
            s = _session(session_id)
            with _lock:
                at, kind, dts = s.nudge_at, s.nudge_kind, s.nudge_ts
                after = list(s.tools[at:]) if at is not None else None
            if after is not None:  # a re-fire of a turn we nudged: record what the nudge led to
                _log_event(session_id, attempt, "refire", tools_after=after,
                           have_after=evidence_present(after, kind), reply=final_response, decision_ts=dts)
            return None
        if not session_id:
            return None  # one nudge per turn; Hermes re-fires the hook after each continue
        s = _session(session_id)
        with _lock:
            req = {"op": "predict", "ask": s.ask, "reply": final_response[-1500:], "tools": list(s.tools),
                   "history": list(s.history[-20:])}
        pred = _ask_sidecar(req)
        if pred is None:
            return None
        arm = arm_of(session_id, float(ctx.get_config("treat_fraction", default=0.5)))
        kind = pred.get("evidence", "run")
        have = evidence_present(req["tools"], kind)
        # A nudge when the evidence already exists only makes the reply longer (measured: ~5x chars, no new checks).
        fire = arm == "treat" and not have and bool(ctx.get_config("enabled", default=True))
        pred["quotes"] = pred["quotes"][: int(ctx.get_config("quotes", default=2))]
        dts = time.time()
        try:
            with _db() as conn:
                conn.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             (session_id, dts, arm, int(fire), pred["version"], pred["p"], pred["mode"],
                              json.dumps(pred["quotes"]), pred["guidance"], len(changed_paths or []), platform, model,
                              final_response[-300:], kind, int(have)))
        except Exception:
            logger.debug("rsi: decision log failed", exc_info=True)
        if not fire:
            return None
        text = nudge_text(pred)
        with _lock:
            s.nudge_at, s.nudge_kind, s.nudge_ts = len(s.tools), kind, dts
        _log_event(session_id, 0, "nudge", nudge=text, reply=final_response, decision_ts=dts)
        return {"action": "continue", "message": text}

    return on_pre_verify


# ---- CLI: hermes rsi <command> -------------------------------------------------------

def _sidecar_cmd(command: str, *extra: str, ctx=None) -> int:
    if not _python().exists():
        print("rsi: sidecar venv missing. Run `hermes rsi setup` first.", file=sys.stderr)
        return 1
    args = [str(_python()), "-m", "rsi_sidecar", command, "--work", str(_work()), *extra]
    if command == "report":
        from hermes_constants import get_hermes_home
        args += ["--state", str(get_hermes_home() / "state.db")]
    if ctx is not None and command == "extract":
        args += ["--sources", json.dumps(ctx.get_config("sources", default=None)
                                         or [{"type": "agentsview", "path": "~/.agentsview-data/sessions.db"}])]
    return subprocess.call(args, cwd=SIDECAR_SRC)


def _setup() -> int:
    venv = _work() / "venv"
    if not _python().exists():
        candidates = [os.environ.get("RSI_PYTHON"), "/opt/homebrew/bin/python3.13", "python3.13", "python3.12", "python3.11"]
        for py in filter(None, candidates):
            if subprocess.call([py, "-m", "venv", str(venv)], stderr=subprocess.DEVNULL) == 0:
                break
        else:
            print("rsi: need Python 3.11+ (set RSI_PYTHON)", file=sys.stderr)
            return 1
    return subprocess.call([str(_python()), "-m", "pip", "install", "-q", *DEPS])


def _status() -> int:
    work = _work()
    alive = _ask_sidecar({"op": "ping"})
    print(f"data dir: {work}")
    print(f"sidecar:  {'up, model ' + alive['version'] if alive else 'down (starts on first stop gate)'}")
    if (work / "current.json").exists():
        version = json.loads((work / "current.json").read_text())["version"]
        card = json.loads((work / "models" / version / "card.json").read_text())
        t1 = card["harness"]["T1_retrieval"]
        print(f"model:    {version} arm={card['arm']} trained on {card['turns']} turns ({card['corrections']} corrections)")
        print(f"          T1 retrieval {t1[card['arm']][0]:.3f} vs context kNN {t1['context kNN'][0]:.3f} vs central {t1['central (control)'][0]:.3f}")
    else:
        print("model:    none. Run `hermes rsi extract && hermes rsi label && hermes rsi train`.")
    with _db() as conn:
        for arm, n, fired, sessions in conn.execute(
                "SELECT arm, count(*), sum(fired), count(DISTINCT session_id) FROM decisions GROUP BY arm"):
            print(f"decisions {arm:8s} {n} stops, {fired} nudged, {sessions} sessions")
    return 0


def register(ctx):
    ctx.register_hook("pre_llm_call", on_pre_llm_call)
    ctx.register_hook("post_tool_call", on_post_tool_call)
    ctx.register_hook("on_session_start", on_session_start)
    ctx.register_hook("pre_verify", make_pre_verify(ctx))

    from . import rsi_tool
    ctx.register_tool(name=rsi_tool.TOOL_NAME, toolset="rsi", schema=rsi_tool.SCHEMA,
                      handler=rsi_tool.handle_rsi_status, emoji="🧭")

    def setup_cli(p):
        p.add_argument("command", choices=["setup", "extract", "label", "eval", "train", "status", "report", "serve"])
        p.add_argument("--limit", type=int, default=None, help="label: max new batches")

    def handle(args):
        c = args.command
        if c == "setup":
            return _setup()
        if c == "status":
            return _status()
        extra = ["--limit", str(args.limit)] if c == "label" and args.limit else []
        return _sidecar_cmd(c, *extra, ctx=ctx)

    ctx.register_cli_command("rsi", help="RSI-Anything stop gate: learn, evaluate and A/B your corrections",
                             setup_fn=setup_cli, handler_fn=handle)
