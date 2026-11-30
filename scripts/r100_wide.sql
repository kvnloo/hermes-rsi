-- r100: wider check since 2026-11-29T00:00Z (epoch 1795910400), human-facing sources, no display_kind,
-- lab or proposal wording only.
select 'total', count(*) from messages m join sessions s on s.id=m.session_id
 where m.role='user' and m.timestamp>1795910400 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null;
select datetime(m.timestamp,'unixepoch'), s.source, m.session_id, length(m.content),
 replace(substr(m.content,1,300),char(10),' ')
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1795910400 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null
 and (m.content like '%rsi lab%' or m.content like '%rsi-lab%' or m.content like '%failures track%'
      or m.content like '%failures lane%' or m.content glob '*[^A-Za-z0-9_]P3[^A-Za-z0-9_]*'
      or m.content glob '*[^A-Za-z0-9_]P5[^A-Za-z0-9_]*' or m.content glob 'P[35]*')
order by m.timestamp;
