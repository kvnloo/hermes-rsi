-- r102: look for a Kevin reply on the tokenomics lab. Run read-only, once per profile store (tek, poteto, pc).
-- (A) user rows after 2026-11-30T09:40:00Z, source not kanban/subagent/cron, no display_kind: hand-read heads.
select 'A_total', count(*), ifnull(datetime(max(m.timestamp),'unixepoch'),'-') from messages m
 join sessions s on s.id=m.session_id
 where m.role='user' and m.timestamp>1796031600 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null;
select 'A', datetime(m.timestamp,'unixepoch'), s.source, m.session_id, length(m.content),
 replace(substr(m.content,1,400),char(10),' ')
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1796031600 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null
order by m.timestamp;
-- (B) since 2026-11-29T00:00Z: lab / tokenomics / proposal / model-pin wording, same source filter.
select 'B', datetime(m.timestamp,'unixepoch'), s.source, m.session_id, length(m.content),
 replace(substr(m.content,1,300),char(10),' ')
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1795910400 and s.source not in ('kanban','subagent','cron')
 and m.display_kind is null
 and (m.content like '%rsi lab%' or m.content like '%rsi-lab%' or m.content like '%tokenomics%'
      or m.content like '%model pin%' or m.content glob '*[^A-Za-z0-9_]P[1358][^A-Za-z0-9_]*'
      or m.content glob 'P[1358]*')
order by m.timestamp;
