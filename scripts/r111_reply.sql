-- run inline, once per profile (tek, poteto, pc), state.db opened mode=ro
SELECT strftime('%Y-%m-%dT%H:%M:%SZ','now'), count(*), datetime(max(timestamp),'unixepoch'), sum(m.timestamp > unixepoch('2026-11-30 11:23:00')) FROM messages m JOIN sessions s ON s.id=m.session_id WHERE m.role='user' AND s.source NOT IN ('kanban','subagent','cron') AND m.display_kind IS NULL;
