r78 prereg (written before any count): state.db verified label for hermes turns.
Unit: hermes harness turn (turns.jsonl key; sid hermes:<state.db session id>; turn = user msg to next user msg, matched to turns.started within 5 s).
Test command: terminal call whose command runs pytest, npm test, go test, cargo test, make test, vitest, jest (anchored at command start or after && ; |).
Join: role=tool row with tool_call_id = call id; verified = JSON exit_code==0, failed otherwise.
Denominator: turns with >=1 test run is the outcome target; all-turn base rate reported separately. Train rows only (frozen labels.json split); no test-row association.
Go bar: >=300 train turns with a test run AND >=40 sessions AND >=90% join to turns.jsonl AND false-verified <=10% on 20 hand-checked rows. Else NO-GO.
Sources: poteto and tek state.db reported separately.
