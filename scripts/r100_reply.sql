-- r100: user-role rows after 2026-11-30T06:21:40Z (epoch 1796019700), run read-only per profile store.
select 'total', count(*), ifnull(datetime(max(timestamp),'unixepoch'),'-') from messages
 where role='user' and timestamp>1796019700;
select datetime(m.timestamp,'unixepoch') t, s.source, ifnull(s.parent_session_id,'-') parent, m.session_id,
 length(m.content) n, ifnull(m.display_kind,'-') dk,
 (m.content like '%rsi lab%' or m.content like '%rsi-lab%') lab,
 (m.content glob '*P[356]*') p, (m.content like '%pause%') pz, (m.content like '%approval%') ap,
 replace(substr(m.content,1,140),char(10),' ') head
from messages m join sessions s on s.id=m.session_id
where m.role='user' and m.timestamp>1796019700
 and (m.content like '%rsi lab%' or m.content like '%rsi-lab%' or m.content glob '*P[356]*'
      or m.content like '%pause%' or m.content like '%approval%')
order by m.timestamp;
