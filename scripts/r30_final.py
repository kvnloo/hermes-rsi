R = "/Volumes/sandbox/tek/rsi-lab/"
W = R + "wt/tokenomics/"
n = open(W + "notes/r30.md").read()
i = n.index("Verdict:")
j = n.index("Batches 2-3")
n = n[:i] + ("Prereg verdict (literal): both bars pass. Attribution: INCONCLUSIVE. The bar (0.10 at n=60) was as wide as the effect; the judge shift (0.067) is ~90% of the cumulative gap (0.339-0.263=0.076). "
             "Same-judge comparison: frozen60 under current judge 0.300 vs new 0.263 (CI .217-.316), no drift visible. Judge model: tool-source sessions are claude-opus-5-5 on Nov 20 (poteto, 219) and today (tek, 6), so no model change found. "
             "r29 DRIFT call is downgraded (r29 row not edited). Limits: judge test-retest noise unmeasured (0.90 may be the noise floor); batch1 vs 2-3 difference not separable into luck vs call variance; base is all-label 0.339, not harness split; post script written after labelling.\n") + n[j:]
n = n.replace("So batch 1 (0.228) was partly low luck; drift to be treated as ~0.26 vs 0.34, mixed judge/population.",
              "Next: P7 cost x correction uses only current-judge labels (the 300, growing); never pool with frozen labels unless a frozen subsample is relabelled under the same judge.")
open(W + "notes/r30.md", "w").write(n)
row = ("| 30 | 2026-11-29T14:40Z (date -u) | Current judge reproduces frozen labels on 60 frozen hermes turns (prereg 9fb6a03: agree>=0.85 and abs dRate<=0.10), plus P7 batches 2-3 descriptive | 9fb6a03, 1824982 + final commit (scripts/r30_prep.py, r30_post.py, notes/r30*.md, results/r30_out.json); labels in work/p7, work/p7_drift; frozen md5 unchanged; not harness split | "
       "agreement 0.90 (bar .85 pass), rate 0.367 -> 0.300 (d .067, bar pass, but 5 vs 1 discordant toward fewer corrections; bar as wide as the effect); new turns batches 2-3 38/120 = 0.317, cumulative 79/300 = 0.263 (CI .217-.316) vs frozen all-label 0.339 | "
       "INCONCLUSIVE (bars pass; judge shift ~90% of the gap, cause unidentified; r29 DRIFT downgraded; judge model opus-5-5 both dates; advisor consulted twice) | 2 (3 guardrail) | P7 cost x correction on current-judge labels only (300, grow if needed); never pool with frozen labels without same-judge relabel |\n")
for p in (W + "LEDGER.md", R + "tracks/tokenomics/LEDGER.md"):
    open(p, "a").write(row)
import shutil
shutil.copy(W + "notes/r30.md", R + "tracks/tokenomics/notes/r30.md")
shutil.copy(W + "scripts/r30_post.py", R + "tracks/tokenomics/scripts/r30_post.py")
