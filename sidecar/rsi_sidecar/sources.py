"""Source adapters: each yields Turns from one transcript store.

Turn = the human's ask, the agent's last reply before the human spoke again, the
tools it called in between, and the human's follow-up. Machine text injected into
the user role (harness notices, relays, eval prompts) is not a human and never
splits a turn.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator

OOB = re.compile(r"\[OUT-OF-BAND USER MESSAGE[^\]]*\]\s*(.*?)\s*\[/OUT-OF-BAND USER MESSAGE\]", re.S)
MACHINE = re.compile(
    r"^\s*(\[|<|Caveat:|Message from|Delegated task|:|\u2063|You've reached|The beginning of|New note on|"
    r"Conversation summary|✔ \[|/loop |This session is being continued|Base directory for this skill|You label follow-up)")
TEMPLATE_MIN = 8  # a 28-char prefix seen this often is a harness template, not a person
CODING_AGENTS = ("hermes", "claude", "omp", "codex", "opencode", "cursor", "cursor-ide", "pi", "kimi", "antigravity-cli")


@dataclass
class Turn:
    sid: str
    agent: str
    started: str
    ask: str
    reply: str
    tools: list[str] = field(default_factory=list)
    next: str = ""

    @property
    def key(self) -> str:
        return hashlib.sha1(f"{self.ask}\x00{self.reply[-500:]}\x00{self.next}".encode()).hexdigest()[:16]

    def to_json(self) -> str:
        return json.dumps({**asdict(self), "key": self.key})

    @classmethod
    def from_json(cls, line: str) -> "Turn":
        d = json.loads(line)
        d.pop("key", None)
        return cls(**d)


def _prefix(text: str) -> str:
    return re.sub(r"\s+", " ", text)[:28]


class HumanFilter:
    def __init__(self, user_texts):
        counts = collections.Counter(_prefix(t) for t in user_texts if t)
        self.templates = {p for p, k in counts.items() if k >= TEMPLATE_MIN}

    def __call__(self, content: str) -> str | None:
        m = OOB.search(content or "")
        text = (m.group(1) if m else content or "").strip()
        if not text or len(text) > 1200 or MACHINE.match(text):
            return None
        if _prefix(text) in self.templates and len(text) > 28:  # short replies ("continue") are people
            return None
        return text


def _turns(rows, tools_by_message, human) -> Iterator[Turn]:
    """rows: (sid, agent, started, message_id, role, is_human_candidate, content) ordered by session, ordinal."""
    sid = ask = reply = None
    used: list[str] = []
    for s, agent, started, mid, role, candidate, content in rows:
        if s != sid:
            sid, ask, reply, used = s, None, None, []
        if role == "assistant":
            if content and content.strip():
                reply = content.strip()[-1500:]
            used += tools_by_message.get(mid, [])
            continue
        if role == "tool":
            used += tools_by_message.get(mid, [])
            continue
        text = human(content) if role == "user" and candidate else None
        if text is None:
            continue
        if ask and reply:
            yield Turn(s, agent, started or "", ask, reply, used, text)
        ask, reply, used = text, None, []


def agentsview(path: str, agents=CODING_AGENTS) -> Iterator[Turn]:
    c = sqlite3.connect(f"file:{Path(path).expanduser()}?mode=ro", uri=True)
    ph = ",".join("?" * len(agents))
    human = HumanFilter(t for (t,) in c.execute("select substr(content, 1, 200) from messages where role = 'user'"))
    tools = collections.defaultdict(list)
    for mid, name in c.execute(
            f"select t.message_id, t.tool_name from tool_calls t join sessions s on s.id = t.session_id where s.agent in ({ph})", agents):
        tools[mid].append(name)
    rows = c.execute(f"""
        select s.id, s.agent, s.started_at, m.id, m.role,
               m.is_system = 0 and m.source_type in ('', 'user', 'typed', 'USER_INPUT', 'queued'),
               substr(m.content, 1, 3000)
        from sessions s join messages m on m.session_id = s.id
        where s.is_automated = 0 and s.deleted_at is null and s.agent in ({ph})
        order by s.id, m.ordinal""", agents)
    yield from _turns(rows, tools, human)


def hermes_state(path: str) -> Iterator[Turn]:
    c = sqlite3.connect(f"file:{Path(path).expanduser()}?mode=ro", uri=True)
    human = HumanFilter(t for (t,) in c.execute("select substr(content, 1, 200) from messages where role = 'user'"))
    tools = {mid: [name] for mid, name in c.execute("select id, tool_name from messages where role = 'tool' and tool_name is not null")}
    rows = c.execute("""
        select s.id, 'hermes', datetime(s.started_at, 'unixepoch'), m.id, m.role,
               s.source not in ('tool', 'cron', 'subagent'), substr(m.content, 1, 3000)
        from sessions s join messages m on m.session_id = s.id
        where m.active = 1
        order by s.id, m.id""")
    yield from _turns(rows, tools, human)


def jsonl(path: str) -> Iterator[Turn]:
    with open(Path(path).expanduser()) as f:
        for line in f:
            if line.strip():
                yield Turn.from_json(line)


ADAPTERS = {"agentsview": agentsview, "hermes_state": hermes_state, "jsonl": jsonl}


def collect(sources: list[dict]) -> list[Turn]:
    """Read every configured source; drop duplicates (one session can live in two stores)."""
    seen, out = set(), []
    for spec in sources:
        spec = dict(spec)
        kind = spec.pop("type")
        for turn in ADAPTERS[kind](**spec):
            if turn.key not in seen:
                seen.add(turn.key)
                out.append(turn)
    return out
