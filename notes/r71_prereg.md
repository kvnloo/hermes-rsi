# r71 prereg (written before any test-set number)
Facts (orientation, from code): T3 target = labels.json (same as r70 labels==1); rows = turns started >= harness.json cutoff (same as r70 test);
live gate input = MiniLM(ask)+MiniLM(reply[-1000:])+tool counts, LR C=0.3 balanced, fit on train only (so eval is not inflated by train/test overlap;
the live model 20261120 file itself saw later rows but this experiment refits on train only).
Hypothesis: joint char-TFIDF(ask[:2000]) + char-TFIDF(reply[-1000:]) LR (train-only fit) beats the gate (re-fit per harness.py) at predicting correction.
Spec fixed: char_wb 2-4, min_df 3, max_features 60000 each, sublinear_tf, class_weight balanced; C in {0.3,1,3} chosen by 5-fold session-grouped CV AUC on train only. Fit once, score test once.
Primary: paired delta AUC (joint - gate) on same test rows, session-clustered bootstrap 1000 reps. Bar: delta>=0.05 AND CI lower>0.
Secondary: recall@10% both (gate live 0.146); gate AUC must reproduce ~0.554 (+-0.01) else the finding is a mismatch. Also joint vs r70 ask-only LR (0.553).
Power: r70 CI half-width ~0.06 so +0.05 is at detection edge; INCONCLUSIVE likely/acceptable. Reply tail = agent's own reply only; nothing from owner's next msg. Test already seen in r70 (reuse noted).
Even a pass is ranking-only; no PROPOSAL without recall@10% beating the gate.
