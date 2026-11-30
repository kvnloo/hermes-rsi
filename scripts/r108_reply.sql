SELECT 'now', strftime('%Y-%m-%dT%H:%M:%SZ','now');
SELECT 'bound', datetime(1796036520,'unixepoch');
SELECT 'control', count(*), datetime(max(timestamp),'unixepoch') FROM messages m JOIN sessions s ON s.id=m.session_id
 WHERE m.role='user' AND s.source NOT IN ('kanban','subagent','cron') AND m.display_kind IS NULL;
SELECT datetime(m.timestamp,'unixepoch'), s.source, replace(substr(m.content,1,300),char(10),' ')
 FROM messages m JOIN sessions s ON s.id=m.session_id
 WHERE m.role='user' AND s.source NOT IN ('kanban','subagent','cron') AND m.display_kind IS NULL
 AND m.timestamp > 1796036520 ORDER BY m.timestamp;
