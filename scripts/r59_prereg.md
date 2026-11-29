# r59 prereg (committed before the query)
Hypothesis: among poteto kanban sessions in the live decisions log, the assigned arm (intention-to-treat, NOT fired) changes the
re-dispatch rate (a later session with the same task id starts after this session's last message): treat vs control.
Unit: decision row's kanban session; task id from first user msg ("# Kanban task t_..."); poteto state.db.
Same exclusions as r4 (tasks >10 sessions, last-24h censor). Report n per arm, events per arm, rate difference, task-cluster
bootstrap 95% CI (1000, seed 0), funnel. Bar for any claim: >=100 re-dispatch events total and CI excluding 0; below that
the verdict is INCONCLUSIVE. data.db read immutable, -wal not checked, so counts are a lower bound.
