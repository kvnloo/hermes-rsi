"""r108 positive control for pc (read only, counts only): same filters as r108_reply.py, no time cutoff."""
import sqlite3

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/pc/state.db?mode=ro", uri=True)
print("pc all-time", c.execute(
    "select count(*),datetime(max(m.timestamp),'unixepoch') from messages m join sessions s on s.id=m.session_id "
    "where m.role='user' and s.source not in ('kanban','subagent','cron') and m.display_kind is null").fetchone())
