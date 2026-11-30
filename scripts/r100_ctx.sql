-- r100: both sides of tek session 20261129_200151_e2b8e7, 07:00Z to 09:15Z, read-only.
select datetime(timestamp,'unixepoch'), role, length(content), substr(content,1,2500)
from messages where session_id='20261129_200151_e2b8e7' and role in ('assistant','user')
 and timestamp between 1796022000 and 1796030100 and length(content)>0
order by timestamp;
