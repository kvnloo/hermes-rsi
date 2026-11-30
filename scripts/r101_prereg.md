# r101 prereg: exposure of kanban workers to the "unattended-no-approval" preload (no outcomes)
Hypothesis: the preload began after the r10 window and now covers most kanban sessions (if so, r89's replication
population differs from r10's by treatment, not only by time).
Marker (exact substring, any user-role row of a source='kanban' session, active or not):
  launched this CLI session with the "unattended-no-approval" skill preloaded
Unit: kanban session in tek/poteto/pc state.db (ro), bucketed by sessions.started_at.
Windows: PRE = [2026-11-28T00:00Z, B=1795944934 (r10 commit, 11-29 09:35:34Z)); POST = [B, 11-30T10:00Z).
LAST6 = [11-30T04:00Z, 10:00Z). Also a daily table per profile from 11-20.
Bars (pooled over 3 profiles; need >=20 kanban sessions in PRE and in POST, else INCONCLUSIVE):
  KEEP: share(POST) - share(PRE) >= 0.50 AND share(LAST6) >= 0.50.
  DROP: share(POST) - share(PRE) < 0.10 (lead dead as an explanation of change).
  else INCONCLUSIVE. KEEP says exposure changed; it says nothing about timeouts.
Not computed: any approval_timeout or tool-result outcome. Not harness.json.
Disclosed reads before this prereg: 3 poteto kanban user rows containing the string (earliest seen 11-30 05:36Z,
query restricted to rows after about 05:03Z); r100 saw the preload in poteto from 06:50Z and pc from 07:35Z;
system_prompt column holds no marker (poteto, today); the skill text head; tek gui session 20261130_034439_e65f74
09:44-10:01Z (a live change to approval cards is being made there; it quotes card counts).
