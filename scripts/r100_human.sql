-- r100: hand-read list: user rows after 06:21:40Z, source not kanban/subagent/cron, no display_kind.
select datetime(m.timestamp,'unixepoch'), s.source, m.session_id, length(m.content),
 replace(substr(m.content,1,400),char(10),' ')
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1796019700 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null
order by m.timestamp;
