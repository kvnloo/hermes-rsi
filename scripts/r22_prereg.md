# r22 prereg (written before script/run): dropped-turn measurability gate
Hypothesis: a dropped turn (agent leaves a short no-tool ack, then silence until Kevin pings) is readable from state.db.
Proxy rule D: interactive source (gui,tui,local,acp,api_server,desktop), profiles tek/poteto/pc, sessions started 2026-11-20..11-29.
For each user message U2 whose previous message in the session is assistant with no tool_calls (finish_reason != tool_calls):
  A = that assistant text length <=300 chars ("short ack", ie no real answer), B = >300 chars. Ping = U2 content <=8 chars containing '?', gap >=120 s.
Gates: G1 positive control tek gui 5be243 (msg 302283->302631) classified A+ping. G2 >=20 A+ping events in the whole window, else VOID.
Metric (one): ping rate after A vs after B (per assistant-final), lift = rateA/rateB, session-bootstrap CI. Bar: lift >=3 and CI lower >1.
Also report: events, summed gap hours, train(<11-26)/test(>=11-26) split. Anything else = post hoc. Attribution of a proxy only; nothing is fired.
