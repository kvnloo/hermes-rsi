-- r104: reply search part A only, newer cutoff 2026-11-30T10:07:00Z. Read-only, once per profile store.
-- user rows, source not kanban/subagent/cron, no display_kind: hand-read heads.
select 'A_total', count(*), ifnull(datetime(max(m.timestamp),'unixepoch'),'-') from messages m
 join sessions s on s.id=m.session_id
 where m.role='user' and m.timestamp>1796033220 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null;
select 'A', datetime(m.timestamp,'unixepoch'), s.source, m.session_id, length(m.content),
 replace(substr(m.content,1,400),char(10),' ')
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1796033220 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null
order by m.timestamp;
