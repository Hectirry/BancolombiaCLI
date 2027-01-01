# Researcher E — automated rule search

Interpreter: `/tmp/claude-0/s/310785808759/scratchpad/challenge/venv/bin/python`
Predictor: `/tmp/claude-0/s/310785808759/scratchpad/challenge/E/predict.py` (0.8 s a call; needs `lib.py` and `params.npz` beside it)

## The idea
Stop writing rules by hand. Build a bank of features, generate rules mechanically by the ten
thousand, and ask the one question that decides whether *any* search can work: **does a rule's record
on one stretch of nights predict its record on the next?** The recipe (`PREREG.md`) was written
before the first run on the real nights and was run once.

## What was built
- **Feature bank** (`lib.py`), per item, per machine, from nights < t only, z-scored across the items
  of each night. 41 raw columns for the 16 balls, 43 for the 43 mains: counts over the last
  1/2/3/5/10/20/50/100/200 nights and all-time, absence and its log, exponential averages
  (half-lives 2–150), pooled and per-item return hazard at the current absence, lag-1 and lag-2
  successor lift, pair-context successor (balls), co-occurrence with last night (mains),
  weekday- and month-conditional lift (next weekday inferred from the past, 99.8 % right), the same
  frequency/absence/average columns on the other machine, cross-machine successor, same-night
  pairing and synchrony counts, and layout columns (number, parity, distance to last night's draw,
  neighbour / same digit / same decade, equal to last night's Súper Balota or mains).
  Plus 120 random non-linear columns (product, max, min, abs, square, gate, threshold) → 161 / 163.
- **Leak audit**: truncating the history at night 650 reproduces every earlier row exactly; over 80
  fair machine-histories no column averages away from chance (largest |mean z|·√n = 2.6 of 163).
- **Rules**: Stage 0 = every column alone, both signs; Stage A = 10 000 random sparse linear
  combinations (2–6 columns); the same rules on both machines. Stage ES = (50+200) evolutionary
  strategy, 25 generations, fitness on discovery only, one run per machine × target.
- **Split**: discovery = nights 401–700 (300), confirmation = 701–859 (159), walk-forward in both.
  Skill = chance mean rank − mean rank of the drawn item(s) (8.5 balls, 22 mains).
- **Baseline**: the same rules on 140 simulated fair pairs of machines with the same dates (Stage 0 +
  the first 3 000 of Stage A; the real history rescored on that same subset for the p-values).
- **Positive control**: 6 simulated pairs in which last night's items are twice as likely.

## How many things were tried
Real nights: 10 322 ball rules and 10 326 main rules on each of two machines (41 296 scorings) plus
4 × 5 000 ES rules = **61 296 rule scorings, 40 648 distinct rules**. One configuration, run once,
nothing re-tuned after confirmation was seen. 62 summary statistics were read against the baseline.

## Key result — a rule's discovery record does not predict its confirmation record
Spearman correlation across all rules, discovery skill vs confirmation skill:

| | real | fair baseline (mean ± sd, 95 % band) | P(fair ≥ real) |
|---|---|---|---|
| Baloto balls | −0.255 | 0.01 ± 0.19, −0.41…+0.40 | 0.92 |
| Revancha balls | +0.261 | −0.02 ± 0.20, −0.39…+0.39 | 0.085 |
| Baloto mains | −0.256 | −0.03 ± 0.19, −0.35…+0.34 | 0.87 |
| Revancha mains | −0.267 | 0.02 ± 0.20, −0.32…+0.43 | 0.92 |
| mean of the four | −0.129 | 0.00 ± 0.10 | 0.90 |

Three of four are negative; none leaves the fair band. With the planted effect the same statistic
is +0.85 for mains (0.80–0.90) and +0.31 for balls (−0.02…+0.63).
Note the baseline's width: ±0.19 with thousands of rules, because they share 160 columns (about
1/0.19² ≈ 27 independent rules). A "correlation over 10 000 rules" has no naive p-value.

**Twin machines** (same rule, Baloto 401–859 vs Revancha 401–859): balls −0.173, mains −0.288
(fair 0 ± 0.21 / 0.18; planted +0.33…+0.67 and +0.87…+0.94). Baloto discovery → Revancha
confirmation: +0.04 and −0.39. Baloto's top 1 % scored on Revancha: mean z −0.47 (balls), −1.14
(mains). Nothing carries over. Pooling both machines: −0.18 (balls) and −0.44 (mains; the most
extreme number in the whole table, two-sided p ≈ 0.03 uncorrected among 62, and in the direction
that hurts selection).

**Best on discovery, scored on confirmation** (z of the mean rank; fair sd 1.0, 0.56, 0.48, 1.0):

| | best disc z (fair 3.24 ± 0.42) | top 1 | top 10 mean | top 1 % mean | top 1 % ensemble | ES: disc z → conf z (fair 6.4 ± 0.5 → 0.04 ± 0.97) |
|---|---|---|---|---|---|---|
| Baloto balls | 3.28 | −1.06 | −0.49 | −0.67 | −1.14 | 5.86 → −1.08 |
| Revancha balls | 3.87 | +1.52 | +0.85 | +0.59 | +0.66 | 6.86 → +0.37 |
| Baloto mains | 3.47 | −0.78 | +0.53 | −0.15 | −0.68 | 5.86 → +0.24 |
| Revancha mains | 3.08 | +1.68 | −0.27 | −0.41 | −0.76 | 5.76 → −2.01 |

Top-2 hit rate of the top-1 % ensemble on confirmation: 13.2 % and 10.1 % (chance 12.5 %); top-5
mains matches 0.604 and 0.541 a draw (chance 0.581). The evolutionary strategy reaches z ≈ 6 on 300
discovery nights — and reaches 6.4 ± 0.5 on a fair machine: selection, not learning. (The fair
figures for "best" are for the 3 322-rule subset; the real history on that subset gives 3.11, 3.87,
2.98, 2.97.) The best single rule over all 459 nights is on Revancha balls and is the same one that
led on discovery: in essence "avoid balls seen on Baloto in the last 20 nights or on Revancha in the
last 3" (z = 3.87 on discovery, +1.52 on confirmation, 4.02 on both). A fair machine's best rule
reaches 4.02 in 5 % of histories, and the best of the four machine × target cells in 14 %; the same
rule family on Baloto goes the other way (Revancha's top 1 % scored on Baloto: mean z −0.65).
It is inside the frozen Revancha-balls ensemble, so the lockbox will judge it.

**Power, honestly.** For mains the method would have caught a 2× repeat effect outright (ensemble
z +4.5 on confirmation, 1.00 matches a draw). For the Súper Balota a 2× effect on one ball is only
z ≈ +1 on 159 nights; there the twin-machine correlation is the sensitive statistic (planted
+0.33…+0.67, real −0.17).

## What `predict.py` does
The pre-registered recipe, with no branch on the result: for each machine and target, the mean of
the unit-norm weight vectors of the top 1 % (103 rules) of Stage 0+A by skill over all design nights
401–859, applied to the feature bank built from the history it is given. In-sample z of the four
frozen rules: 5.29, 4.01, 4.02, 4.16 — pure selection, as the ES line above shows. What they say:
Baloto balls lean to balls frequent lately on Revancha; Revancha balls avoid balls recent on either
machine; Baloto mains follow the per-number return hazard; Revancha mains follow Baloto's all-time
frequency. Four different stories on twin machines, none of which transfers.

## Forecast for the lockbox
Chance on all four metrics, both machines: top-2 ≈ 12.5 % (18.75 ± 4.05 hits in 150), ball mean rank
8.5 ± 0.38, 0.581 ± 0.056 mains matches a draw, mean rank 22 ± 0.43. I expect no metric beyond
|z| 2 and would read one that is as the family's luck. Selecting rules by their record cannot work
here: the record carries no information about the next stretch, whatever the search.

## Files
`PREREG.md`, `lib.py`, `analysis.py`, `search.py`, `null.py`, `real_subset.py`, `summary.py`,
`leaktest.py`, `predict.py`, `params.npz`, `results/` (real.json, summary.json, null_*.json,
planted2.json).
