# Researcher M — the physical mechanism and its schedule

Design nights only (1–859, 2018-01-03 to 2026-01-07). Nothing else was opened.

## The idea

A real edge in a mechanical lottery comes from the machinery: a ball set with a
defect, a machine that favours something, a procedure that leaks. Pooled over
the whole history such a cause can cancel out and still show under the
condition that selects it — a weekday, a rotation, the other machine, an era.
So: test every condition a physical cause would act through, on both machines,
against permutation of nights or a fair-machine Monte Carlo, count the
comparisons, and predict with shrunken conditional frequencies on whatever
carries more dispersion than chance.

## What was tested (143 hypotheses, 339 statistics; Bonferroni at 143: p < 0.00035, |z| > 3.57)

Null for every χ²: 2 000 permutations of the nights (1 000 for the 43×43
tables). Each table also has a max-cell statistic (one hot ball in one
condition), calibrated the same way. `tests.py`, `tests2.py`; full output in
`tests_out.txt`, `tests2_out.txt`.

| Family | Tests | Smallest p / largest z | Verdict |
| --- | --- | --- | --- |
| 1. Calendar: weekday (Mon/Wed/Sat), month, year, era of 100 nights, days since previous draw × ball, mains × 2 machines | 20 | Baloto ball ~ weekday χ² 47.8 vs 30.1, p = 0.024 (its twin Revancha: 30.0 vs 29.8, p = 0.45); days-since-previous is the same table (p = 0.033). Everything else p > 0.14 | noise |
| 2. Rotation: draw index mod k, k = 2..12 × ball, mains × 2 machines, plus an omnibus max over k | 44 + 4 | Revancha ball mod 7 χ² 121.2 vs 89.9, p = 0.010; omnibus over k p = 0.11. Other omnibus p: 0.56, 0.69, 0.59 | noise |
| 2b. Latent ball sets: pair co-occurrence dispersion; mixture of 2 and 3 multinomials per machine; a class shared by both machines the same night (likelihood ratio vs 120 fair histories); Markov / periodic / cross-machine structure of the fitted class | 19 | Mixture LR z between −0.85 and +0.20; pair dispersion −1.19 and −0.03; class autocorrelation p ≥ 0.095, periodogram p ≥ 0.70; R class t vs B class t+1 p = 0.04 | noise |
| 3. Cross-machine and cross-lag: ball×ball (same night, t→t+1 both directions, own lag), mains×mains (same night, cross lag, own lags 1–3), ball×mains (same night own and cross, lag 1 own and cross), ball number among its own mains | 40 | Revancha mains t → Baloto mains t+1 overlap 0.514 vs 0.581 (z −2.90, p = 0.004), reverse direction +0.81; Baloto mains t vs t+2 z −2.67; Baloto mains t × Revancha ball t+1 χ² p = 0.0085; same-night ball χ² p = 0.17 and same ball 40 vs 53.7 (z −1.93), as in the registry | noise |
| 4. Drift: trend Σz², max CUSUM, split-half correlation × ball, mains × 2 machines; split-half vs fair Monte Carlo | 16 | all p > 0.08; split-half correlations −0.02 to −0.20, fair sd 0.15 (mains) and 0.26 (ball) | noise |

With 143 tests the smallest p a fair pair of machines hands out is about 0.007;
the smallest seen is 0.004. Nothing is within a factor ten of the threshold.
The strongest item is a *deficit* (Revancha's numbers avoided by Baloto the
next night): a shared ball set or a swapped machine would produce an excess,
and the mirror direction has the opposite sign.

Not testable: "first draw after a longer pause" — the history has one pause
(2020-03-21 → 2020-04-29); the days-since-previous-draw table (2/3/4) stands in.
Mains over time are, if anything, slightly under-dispersed (era and year χ² z
−1.02, −1.26, −1.06, −0.61; Baloto pair dispersion −1.19), the same direction as
the registry's "too uniform" watch item and not significant here.

## The predictor (`predict.py` → `model.py`, config `eb_full`)

For the next night and each machine, each condition is a table (level × ball or
level × number) over the history. The relative deviation of every ball/number
at the level that applies to the next night is shrunk by the normal–normal
empirical-Bayes factor τ²/(τ² + σ²), where τ² is the method-of-moments excess of
that table's χ² over its fair expectation: a table no more dispersed than chance
gets weight exactly 0. The shrunken deviations are added; ties go to the higher
all-time frequency, then the lower number. Conditions: weekday, month and
days-since-previous of the next draw (date inferred from the Mon/Wed/Sat
schedule), index mod 2..12, previous ball on the own and the other machine (for
the ball), repeat/avoid of the previous numbers on the own and the other machine
(for the mains), trailing 100 nights against earlier blocks, pooled frequency.
No tuned parameter, no parameter file, no randomness; 0.2 s a call.

Weights on the full design, to show what it is leaning on: Baloto ball weekday
0.46 and days-since 0.40; Baloto mains "avoid Revancha's previous numbers" 0.88;
Revancha ball mod 7 0.26; everything else ≤ 0.18, most 0.

## Walk-forward (pick for night t from nights < t; `wf.py`), 7 configurations

Pooled z = both machines, ball rank and mains rank combined; positive = better than chance.

| Config | Develop 401–700 | Confirm 701–859 | Top-2 ball hits 401–859 (114.75 expected of 918) | Top-5 mains matches a draw (0.5814) |
| --- | --- | --- | --- | --- |
| all-time hot (reference) | −1.23 | +0.10 | 113 | 0.5850 |
| all-time cold (reference) | +1.25 | −0.21 | 117 | 0.6122 |
| **eb_full (frozen)** | **+0.28** | **−0.88** | **112 (z −0.27)** | **0.5447 (z −1.63)** |
| calendar only | −0.40 | −0.16 | 123 | 0.5392 |
| rotation only | +0.74 | −0.50 | 126 | 0.5730 |
| lags only | −0.54 | +1.04 | 111 | 0.5850 |
| drift only | −0.74 | +0.23 | 112 | 0.5773 |

Every configuration changes sign between the two windows. The develop leader
("cold", +1.25) is what the best of seven noises looks like (P ≈ 0.54) and went
to −0.21 on confirm. `eb_full` was frozen because it is the line's own model
and selects nothing; its confirm result was read once, after the choice.
Per-machine detail of `eb_full` on confirm: Baloto top-2 17/159 (z −0.69), ball
rank 8.81; Revancha 27/159 (+1.71), 8.26; mains top-5 0.554 and 0.472 a draw
(−0.52, −2.03); mains rank 22.30 and 22.36.

## Forecast for the lockbox

Chance on all four metrics: about 37.5 top-2 hits in 300 machine-nights (sd
5.7), ball rank 8.5 ± 0.27, top-5 matches 0.581 ± 0.039 a draw, mains rank
22.0 ± 0.30. I expect |z| < 2 on each and no Bonferroni survivor. If the
lockbox moved the draw of some night off the Mon/Wed/Sat schedule, the calendar
conditions get the wrong label for that night; it changes nothing material.

## Count

143 hypothesis tests (339 one-sided statistics), 7 predictor configurations
replayed (one frozen), no parameter tuned, one look at the confirm window.
