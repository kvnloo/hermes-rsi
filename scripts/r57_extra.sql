-- run: sqlite3 "file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro" < r57_extra.sql  (no window filter)
select substr(content, instr(content,'[Tool loop')+1, 40) m, count(*) from messages where role='tool' and content like '%[Tool loop%' group by m;
select tool_name, count(*), count(distinct session_id), count(distinct date(timestamp,'unixepoch')) from messages where role='tool' and content like '%same_tool_failure_warning; count=3;%' and tool_name in ('read_file','vision_analyze','terminal') group by tool_name;
select tool_name, date(timestamp,'unixepoch'), count(*), count(distinct session_id) from messages where role='tool' and content like '%same_tool_failure_warning; count=3;%' group by 1,2;
select tool_name, round(avg(sp),1), round(max(sp),1) from (select tool_name, session_id, max(timestamp)-min(timestamp) sp from messages where role='tool' and content like '%same_tool_failure%' and tool_name in ('read_file','vision_analyze') group by 1,2) group by 1;
select tool_name, count(*), count(distinct session_id) from messages where role='tool' and content like '%Tool loop hard stop%' group by 1;
