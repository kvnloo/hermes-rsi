"""Round 18 orientation (no outcome metric): shape of tek cron Opus sessions."""
import sqlite3
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
q = lambda s: db.execute(s).fetchall()
W = "source='cron' and model='claude-opus-5-5' and started_at>=1795336911.9"
print(q("select substr(prompt_cache_clock,1,200),count(*) from sessions where %s group by 1 order by 2 desc limit 5" % W))
print(q("select role,count(*),sum(token_count is not null) from messages where session_id in (select id from sessions where %s) group by 1" % W))
print(q("select count(*),sum(_compressed_summary),sum(compacted),sum(active=0) from messages where session_id in (select id from sessions where %s)" % W))
print(q("select avg(api_call_count),avg(cache_write_tokens),avg(cache_read_tokens),count(distinct system_prompt_hash),count(distinct title),count(*) from sessions where %s" % W))
print(q("select count(*) from sessions where %s and parent_session_id is not null" % W))
