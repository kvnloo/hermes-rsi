-- r106: reply search part A, cutoff 2026-11-30T10:50:00Z (1796035800). Read-only, once per profile store.
-- control: same filters, older cutoff 10:00:00Z (1796032800); count only.
select 'control_since_1000', count(*), ifnull(datetime(max(m.timestamp),'unixepoch'),'-') from messages m
 join sessions s on s.id=m.session_id
 where m.role='user' and m.timestamp>1796032800 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null;
select 'A_total', count(*), ifnull(datetime(max(m.timestamp),'unixepoch'),'-') from messages m
 join sessions s on s.id=m.session_id
 where m.role='user' and m.timestamp>1796035800 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null;
select 'A', datetime(m.timestamp,'unixepoch'), s.source, m.session_id, length(m.content),
 replace(substr(m.content,1,400),char(10),' ')
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1796035800 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null
order by m.timestamp;
