# Researcher E — recipe written BEFORE any confirmation number was looked at

(written 2026-12-25, before `search.py` was run for the first time)

## Rule space
- Feature bank per item (16 balls / 43 mains), per machine, from nights < t only, standardised
  across the items of each night (z-score): `lib.py`.
- Derived non-linear columns: 120 random (op, a, b) over the raw columns (product, max, min, abs,
  square, gate, threshold), seed 20261225, also standardised.
- Stage 0: every bank column alone, both signs.
- Stage A: 10 000 random sparse linear rules (2–6 columns, N(0,1) weights, unit norm), seed 1.
  The same rules are applied to both machines.
- Stage ES: (50+200) evolutionary strategy, 25 generations, started from the 50 best Stage 0+A
  rules on discovery, fitness = discovery only. Per machine and target.

## Split
DISCOVERY = nights 401–700 (300), CONFIRMATION = nights 701–859 (159), walk-forward in both.

## Fitness
Skill = chance mean rank − mean rank of the drawn item(s) (8.5 for balls, 22 for mains);
ties broken by a fixed jitter. Top-2 (balls) and top-5 (mains) hits are reported, not selected on.

## Key statistic
Spearman correlation across all Stage 0+A rules between discovery skill and confirmation skill,
for balls and mains on each machine (4 numbers), judged against the same rules run on simulated
fair pairs of machines with the same dates (two-sided, and one-sided upper 95 %).
Transfer: Spearman between a rule's skill on Baloto 401–859 and on Revancha 401–859, same baseline.
Also: confirmation skill of top-1, top-10 (mean) and top-1 % (mean and ensemble) on discovery,
and of the ES winner.

## What gets frozen — no branch on the confirmation result
`predict.py` = for each machine and target, the ensemble (mean of unit-norm weight vectors) of the
top 1 % of Stage 0+A rules by skill over ALL walk-forward design nights 401–859, machine-specific.
The confirmation result decides only the forecast I state, never the recipe.
ES rules are reported but not frozen (they overfit by construction).

## Count
Everything evaluated is counted and reported (rules × machines × targets, plus ES evaluations).
