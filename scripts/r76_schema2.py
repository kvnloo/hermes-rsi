import sqlite3
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
print(db.execute("select prompt_cache_clock from sessions where source='cron' and prompt_cache_clock is not null limit 1").fetchone()[0][:600])
print(db.execute("select api_call_count, count(*) from sessions where source='cron' and cache_write_tokens>0 group by 1 order by 1 limit 6").fetchall())
print(db.execute("select count(*), count(system_prompt_hash) from sessions where source='cron' and title is not null and cache_write_tokens>0").fetchall())
print(db.execute("select max(started_at) from sessions where source='cron'").fetchall())
