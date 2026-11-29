import sqlite3
c=sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro",uri=True)
for r in c.execute("select id,session_id,tool_name,tool_call_id,timestamp,content from messages where role='tool' and tool_name='read_file' and content like '%hard_stop%' limit 2"): print(r)
for r in c.execute("select id,session_id,tool_name,tool_call_id,timestamp,content from messages where role='tool' and tool_name='read_file' and content like '%same_tool_failure%' and content not like '%hard_stop%' limit 1"): print(r)
