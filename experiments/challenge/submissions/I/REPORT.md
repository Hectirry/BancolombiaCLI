# Researcher I — information theory and symbolic dynamics

Data: `design.json` only (nights 1–859, both machines). Nothing else was opened.
Interpreter: `/tmp/claude-0/s/310785808759/scratchpad/challenge/venv/bin/python`.

## Idea
If the draws have memory of any finite order, a universal coder finds it without being told
where to look, and its code length beats the 4 bits a ball (or log2 C(43,5) a quintet) of the
fair machine. So: (a) close the two OPEN registry items with fair-machine Monte Carlo
baselines, (b) run universal predictors the registry has not tried (PPM-C, LZ78, context
trees on richer and on reduced alphabets, pooled trees over the indicator series, lagged
mutual information), (c) freeze their Bayesian mixture.

## Result in one line
Null everywhere. 433 statistics computed, none past its family's Bonferroni threshold; every
context tree puts 98–100 % of its posterior on "no memory"; no predictor codes the draws
shorter than the constant fair-machine coder.

## 1. OPEN item "recurrence plots / permutation entropy" — closed, null
`open_items.py`, 2 000 simulated fair histories of 859 nights (seed fixed).

Permutation entropy (normalised, ties broken by time order in data and simulation alike),
orders 3–5, of the Súper Balota, the sum and the amplitude of the mains: 18 tests.

| series | order | Baloto | Revancha | fair median (2.5–97.5 %) | z Bal / Rev | p Bal / Rev |
|---|---|---|---|---|---|---|
| Súper | 3 | 0.99721 | 0.99633 | 0.99610 (0.98987–0.99869) | +0.69 / +0.30 | 0.54 / 0.92 |
| Súper | 4 | 0.99232 | 0.99272 | 0.99252 (0.98630–0.99624) | +0.04 / +0.20 | 0.95 / 0.92 |
| Súper | 5 | 0.97775 | 0.98038 | 0.98060 (0.97345–0.98639) | −0.81 / −0.02 | 0.41 / 0.94 |
| sum | 3 | 0.99969 | 0.99965 | 0.99907 (0.99606–0.99988) | +0.93 / +0.88 | 0.21 / 0.26 |
| sum | 4 | 0.99766 | 0.99646 | 0.99635 (0.99282–0.99834) | +1.06 / +0.21 | 0.26 / 0.94 |
| sum | 5 | 0.98527 | 0.98509 | 0.98564 (0.98029–0.98966) | −0.07 / −0.15 | 0.86 / 0.81 |
| amplitude | 3 | 0.99954 | 0.99812 | 0.99800 (0.99361–0.99957) | +1.24 / +0.32 | 0.064 / 0.92 |
| amplitude | 4 | 0.99617 | 0.99584 | 0.99493 (0.99013–0.99761) | +0.76 / +0.59 | 0.49 / 0.62 |
| amplitude | 5 | 0.98592 | 0.98525 | 0.98383 (0.97762–0.98860) | +0.84 / +0.59 | 0.40 / 0.57 |

None below 0.05; smallest p 0.064 against 0.0028.

Recurrence quantification (two nights recur when the Súper Balota is equal; for the mains,
when they share ≥ 2 numbers; main diagonal excluded): 12 tests, smallest p 0.17 (vs 0.0042).

| series | statistic | Baloto | Revancha | fair median (2.5–97.5 %) |
|---|---|---|---|---|
| Súper | recurrence rate | 0.06258 | 0.06220 | 0.06245 (0.06186–0.06340) |
| Súper | determinism (lines ≥ 2) | 0.1209 | 0.1172 | 0.1207 (0.1153–0.1271) |
| Súper | longest diagonal | 4 | 4 | 4 (4–5) |
| mains | recurrence rate | 0.09449 | 0.09512 | 0.09513 (0.09426–0.09612) |
| mains | determinism | 0.1785 | 0.1786 | 0.1808 (0.1752–0.1865) |
| mains | longest diagonal | 5 | 5 | 5 (4–6) |

## 2. OPEN item "NIST SP 800-22 battery" — closed, null (one watch item)
Encodings, each exactly i.i.d. fair bits on a fair machine:
- Súper Balota: 16 = 2⁴, so the four bits of (ball − 1) are fair. One 3 436-bit stream per
  machine, the four bit-planes separately (859 bits each: the temporal structure of "ball
  > 8", …, parity), and both machines interleaved night by night (6 872 bits).
- Mains: 43 is not a power of two and the five numbers are drawn without replacement, so
  per-number bits are biased and dependent. Instead the quintet is mapped to its combinadic
  rank, uniform on [0, 962 598), and the rank goes through Elias block extraction: the range
  is cut into blocks whose sizes are the powers of two in the binary expansion of 962 598; a
  rank in a block of size 2ᵏ emits its k-bit offset. Given the block the offset is uniform,
  so the bits are fair and independent whatever the lengths (≈ 18.2 bits a draw; 15 627 and
  15 661 bits). Checked through the encoder on fair machines: share of ones 0.49993 over
  313 215 bits; runs z mean 0.03, sd 0.98 over 400 histories.

Tests: monobit, block frequency (M = 32), runs, longest run of ones (M = 8, or 128 from
6 272 bits), serial ∇ψ² and ∇²ψ² (m = 3), approximate entropy (m = 2). 13 streams × 7 = 91
p-values, each recalibrated on 2 000 fair bit streams of the same length (the asymptotic NIST
p-values agree to the second decimal).

Below 0.05: 5, against 4.55 expected. Smallest p 0.019 against a Bonferroni threshold of
0.00055. Ten of the thirteen streams have no p below 0.10.

Watch item, not a finding: the runs test on the Elias stream of the mains gives z = +2.35
(Baloto, p 0.019) and z = +2.27 (Revancha, p 0.026) — slightly too many alternations, same
sign on both machines; Stouffer z = +3.27, p = 0.0011. That combination was chosen after
seeing the two cells, the family threshold is 0.00055, and four of the five low p-values are
one correlated cluster on the Revancha stream (monobit z = +2.26 feeds runs, serial and
ApEn). It is the same flavour as the registry's "mains slightly too uniform" hints, it is a
statement about which quintets occur rather than about memory, and it gives no ranking of
numbers. `elias_check.py <history.json>` reprints it for any file; on 150 lockbox nights a
fair machine predicts z ≈ 0 per machine, and an effect of the design-night size would give
only about +1.0 per machine, so the lockbox cannot decide it either.

## 3. Universal predictors and lagged mutual information — null
Walk-forward (`walkforward.py`; every predictor is online, so the row for night t uses nights
< t only). The set of predictors and every constant was written before the first run and not
changed afterwards; dev = nights 401–700 (300), confirmation = 701–859 (159), looked at once.

Balls. Chance: top-2 12.5 %, mean rank 8.5.

| predictor | dev Bal: top-2 (z), rank (z) | dev Rev | confirm Bal | confirm Rev |
|---|---|---|---|---|
| order-0 KT (frequency) | 45 (+1.31), 8.61 (+0.43) | 34 (−0.61), 8.62 (+0.46) | 12 (−1.89), 9.10 (+1.64) | 22 (+0.51), 8.21 (−0.80) |
| PPM-C order 3, escape + exclusion | 39 (+0.26), 8.37 (−0.49) | 41 (+0.61), 8.77 (+1.01) | 18 (−0.45), 8.60 (+0.28) | 18 (−0.45), 8.26 (−0.65) |
| LZ78 parsing tree | 41 (+0.61), 8.75 (+0.93) | 35 (−0.44), 8.81 (+1.18) | 15 (−1.17), 9.50 (+2.73) | 21 (+0.27), 8.16 (−0.92) |
| CTW on parity, depth 8 | 45 (+1.31), 8.61 (+0.43) | 34 (−0.61), 8.65 (+0.55) | 12 (−1.89), 9.04 (+1.49) | 23 (+0.75), 8.19 (−0.85) |
| CTW on quartile, depth 4 | 42 (+0.79), 8.61 (+0.43) | 32 (−0.96), 8.69 (+0.71) | 17 (−0.69), 9.02 (+1.42) | 21 (+0.27), 8.23 (−0.73) |
| CTW on both machines' quartiles, depth 4 | 42 (+0.79), 8.61 (+0.40) | 32 (−0.96), 8.69 (+0.73) | 17 (−0.69), 9.02 (+1.42) | 21 (+0.27), 8.23 (−0.73) |
| CTW, joint ball of the night (own, other) | 43 (+0.96), 8.67 (+0.65) | 32 (−0.96), 8.70 (+0.75) | 12 (−1.89), 9.13 (+1.71) | 23 (+0.75), 8.21 (−0.80) |
| CTW, (other, own) | 43 (+0.96), 8.66 (+0.61) | 34 (−0.61), 8.77 (+1.03) | 12 (−1.89), 9.10 (+1.64) | 22 (+0.51), 8.21 (−0.80) |
| pooled tree over 16 indicator series, depth 8 | 31 (−1.13), 8.68 (+0.68) | 29 (−1.48), 8.76 (+0.96) | 23 (+0.75), 8.89 (+1.08) | 21 (+0.27), 8.21 (−0.80) |
| **Bayesian mixture (frozen)** | 44 (+1.13), 8.39 (−0.40) | 29 (−1.48), 8.74 (+0.91) | 23 (+0.75), 8.72 (+0.59) | 21 (+0.27), 8.29 (−0.58) |

(expected top-2: 37.5 in dev, 19.88 in confirmation; a positive z on rank is worse than chance)

Mains. Chance: 25/43 = 0.581 hits a draw in the top 5, mean rank of the drawn numbers 22.

| predictor | dev Bal: top-5 hits (z), rank (z) | dev Rev | confirm Bal | confirm Rev |
|---|---|---|---|---|
| shrunk frequency | 184 (+0.81), 22.03 (+0.09) | 164 (−0.88), 22.45 (+1.48) | 88 (−0.52), 22.17 (+0.40) | 101 (+1.00), 21.40 (−1.45) |
| pooled tree, own last 8 nights | 163 (−0.97), 22.10 (+0.31) | 175 (+0.05), 22.05 (+0.17) | 102 (+1.11), 21.36 (−1.54) | 87 (−0.63), 22.27 (+0.64) |
| pooled tree, both machines, 3 nights | 165 (−0.80), 21.73 (−0.89) | 172 (−0.20), 21.67 (−1.08) | 97 (+0.53), 21.44 (−1.33) | 98 (+0.65), 21.96 (−0.11) |
| pooled tree, decade pattern, 3 nights | 186 (+0.98), 22.08 (+0.25) | 184 (+0.81), 22.25 (+0.83) | 89 (−0.40), 22.87 (+2.07) | 89 (−0.40), 22.37 (+0.88) |
| **Bayesian mixture (frozen)** | 161 (−1.14), 22.08 (+0.27) | 176 (+0.13), 21.91 (−0.30) | 99 (+0.76), 21.93 (−0.17) | 102 (+1.11), 21.84 (−0.38) |

(expected hits: 174.42 in dev, 92.44 in confirmation)

120 cells; largest |z| 2.73 (LZ78, in the wrong direction), threshold for 120 cells 3.53.
The frozen mixture over all four windows: balls top-2 117 against 114.75 (z = +0.22); mains
538 hits against 533.72 (z = +0.21).

Code length, which is what this line actually measures: no predictor beats the constant fair
coder. Excess log loss per ball in dev, Baloto / Revancha: order-0 +0.024 / +0.007 nats,
PPM-C +0.49 / +0.53, LZ78 +0.24 / +0.22, every CTW ≥ 0. Posterior weight on the root ("no
memory") at night 859: parity 0.978 / 0.985, pooled indicator trees 0.990–0.999, all others
1.000 (prior 0.5). The mixture puts all its weight on the trees whose root is the fair
machine, and none on number-specific frequencies: learning 16 or 43 rates costs more bits
than it returns.

Lagged mutual information (`mi.py`): 8 features of night t − k (own ball, its quartile, the
other machine's ball, sum tercile, amplitude tercile, number of odd mains, number of mains
≤ 21, fullest decade) × 4 targets at night t (ball, ball quartile, sum tercile, the 43
indicators) × lags 1–3 × 2 machines = 192 tests, 2 000 permutations each. Below 0.05: 5,
against 9.6 expected. Smallest: amplitude tercile three nights back → Baloto ball, 0.0468
bits against a permutation mean of 0.0256, p = 0.0038 on 50 000 permutations (G-test 0.0031;
the first 2 000 permutations had said 0.001, a lucky count) against a threshold of 0.00026; a
minimum that small turns up in 52 % of fair families of 192, and the same cell on Revancha is
z = −0.94.

## Count of things tried
433 statistics: 18 permutation-entropy, 12 recurrence, 91 NIST, 192 mutual-information, 120
walk-forward cells (15 predictors × 2 machines × 2 metrics × 2 windows). Two post-hoc looks
(the Stouffer combination, the 50 000-permutation refinement). One predictor design, never
revised: nothing was tuned on the dev window and nothing changed after the confirmation.

## What predict.py does
Re-runs, from scratch on the history given, the nine ball predictors and four main-number
predictors above for each machine, forms the Bayesian mixture (uniform prior, weights =
exp(−cumulative log loss), no free parameter) and ranks by mixture probability. Stateless,
deterministic, no parameter file, 1.2 s on 1 009 nights. On a design prefix it reproduces the
walk-forward row exactly (checked at night 751).

Read the ranking for what it is: at night 860 the mixture's most and least likely balls
differ by a factor of 1.00024, the mains by 1.00003. It is an order among equals, decided by
the residual 0.1–2 % of posterior on short contexts; exact ties (numbers in the same context
in every tree) are broken by label.

## Forecast for the lockbox
Chance on all four metrics for both machines: top-2 near 150/8 = 18.75 hits (sd 4.05), ball
rank near 8.5 (sd 0.38), top-5 mains near 87.2 hits (sd 8.35), mean rank of drawn mains near
22 (sd 0.43). I expect every z inside ±2 and no sign agreement between the machines.
