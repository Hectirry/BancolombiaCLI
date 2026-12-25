# Researcher T — time and frequency structure

Design nights 1–859 only (`design.json`). Nothing else was opened. 2026-12-25.

## The idea

If a ball or a number came out on a cycle — for a while, with a drifting period, in step with the
other machine or with the calendar — its 0/1 indicator series would carry power at some frequency in
some stretch of time, and a projection of that cycle one draw ahead would beat 1/16 and 5/43. So:
scan every indicator series (16 balls + 43 numbers, two machines = 118 series) and the per-draw
summaries of the Korean "sum series" study in time–frequency, judge every scan by the **maximum over
everything it scanned** against 1 000 fair machines replayed on the same 859 dates, then turn the
scan into a walk-forward rule.

## What was tested (fair-machine Monte Carlo, 1 000 histories; p = share of fair histories at or above the real value)

| Scan (what the maximum runs over) | Real | Fair median | Fair 95 % | p |
| --- | --- | --- | --- | --- |
| **Short-time Fourier** (OPEN item), windows 32/64/128/256 draws, 687 822 cells | 23.51 | 20.41 | 27.52 | **0.194** |
| — same, "many weak cycles" (mean of the 118 per-series maxima) | 10.56 | 10.81 | 11.16 | 0.899 |
| **Morlet wavelet** (OPEN item), periods 2.2–199 draws, cone of influence excluded | 15.12 | 17.25 | 20.39 | **0.988** |
| — same, mean of per-series maxima | 10.01 | 10.06 | 10.28 | 0.653 |
| **Drifting frequency**: linear chirps, drift up to ±0.1 cycles/draw over the record, 87 rates | 14.45 | 15.90 | 18.68 | 0.935 |
| — plain periodogram inside it (the registry's test, redone) | 10.74 | 11.62 | 14.66 | 0.803 |
| **Sum series**, autocorrelation lags 1–20, ten series: max \|r\| | 0.113 | 0.099 | 0.123 | **0.151** |
| — Ljung–Box Q(20), largest of ten | 37.93 | 29.84 | 41.38 | 0.105 |
| — periodogram, largest ordinate of ten series | 8.12 | 8.55 | 11.27 | **0.666** |
| — Fisher's g, largest of ten | 0.0189 | 0.0199 | 0.0263 | 0.666 |
| **Baloto × Revancha**: lagged cross-correlation of the summaries, lags −20…20 | 0.091 | 0.098 | 0.123 | 0.758 |
| — coherence of the five summary pairs (Welch 128) | 0.449 | 0.441 | 0.579 | 0.459 |
| — coherence of the 59 twin indicator series | 0.468 | 0.573 | 0.685 | 0.999 |
| — 16×16 χ² of one machine's ball against the other's 1–2 nights away | 243.6 | 245.4 | 275.6 | 0.547 |
| **Calendar, real time**: Lomb–Scargle, periods 6.9 days–8 years, 128 series | 12.25 | 12.07 | 14.94 | 0.455 |
| — named periods (7 d, 14 d, lunar, month, quarter, half-year, year) | 7.68 | 7.38 | 10.15 | 0.418 |

Thirty headline statistics in all (the four families of each of the three spectral scans included),
91 with their sub-statistics. Smallest upper-tail p of the thirty: 0.025 (short-time Fourier,
Revancha numbers only; ×4 families = 0.10). A fair machine hands a smallest-of-thirty near 0.03.

Where each maximum sits, for the record:
- Short-time Fourier: Revancha number 32, a 32-draw window starting at draw 81 (2018-10-10 to
  2019-01-26), period 2 draws. Seven years old and 32 draws long.
- Wavelet: Baloto ball 9, period 4 draws, around draw 769 (June 2025). The real maximum is *lower* than 98.8 % of
  fair histories.
- Chirp: Revancha number 8, drift −0.075 cycles/draw.
- Sum series: strongest autocorrelation is Revancha's odd-count at lag 13, r = −0.113, **corrected
  p = 0.151**; strongest frequency is Revancha's count of numbers ≤ 21 at a period of 2.63 draws,
  normalised power 8.12, **corrected p = 0.666**. Ljung–Box per series: Baloto odd-count 37.9 (alone
  p = 0.013), Revancha sum 34.9 (0.023), Revancha low-count 31.0 (0.055), the other seven 12–19.
- Calendar: Baloto ball 3 at 9.2 days; among named periods Baloto ball 10 at 7 days (p = 0.14 for
  that period alone). Contingency tables on the same dates: weekday × ball χ² 47.8 on Baloto
  (p = 0.024, ×8 tables = 0.19) and 30.0 on Revancha (0.45); weekday × number 0.73 / 0.76;
  month × ball 0.17 / 0.36; month × number 0.36 / 0.40.

Three follow-ups (`extras.py`), each counted:
1. **Too little coherence.** The twin series' maximum coherence (0.468) is below 99.3–99.9 % of fair
   histories and below 99 % of circular shifts of the real Revancha against the real Baloto; the mean
   coherence is ordinary (0.0869 against 0.0875). Two-sided and over thirty statistics that is
   p ≈ 0.1. It joins the registry's "slightly too uniform" watch items (as does the low wavelet
   maximum) and, like them, has no direction: it cannot be bet on.
2. **Does the sum-series autocorrelation replicate between halves?** Correlation of the lag pattern
   (lags 1–20) on nights 1–429 against 430–859, fair sd 0.23: Revancha sum +0.53 (alone p = 0.004),
   Revancha low-count +0.49 (0.022; nearly the same series), Baloto odd-count +0.37 (0.056), Baloto
   sum −0.20. Largest of ten against the fair largest of ten: **p = 0.096**. This is the only thing in
   the whole line that looked back at me, so it got the one extra look described below.
3. **Weekday table.** Baloto's 47.8 is mostly its 32 Monday nights (all since 2025-06-02; 27.0 of the
   47.8) plus ball 10: Monday 5/32, Wednesday 12/414, Saturday 34/413. Wednesday against Saturday
   alone, χ²(15) = 20.4. Ball 10 is already the registry's trailing-scan watch item; this is the
   same run seen by weekday, and Revancha does not show it.

Power (`selftest.py`, planted on fair histories): a ball forced onto a period-7 cycle for the last
200 draws, coming out ~41 % of the time on three draws of every seven and 6 % otherwise, is flagged
by the short-time Fourier maximum in 7 of 20 histories and by the wavelet maximum in 9 of 20; at
~31 % it is 5 and 1 of 20; at ~21 %, none. So "clean" here means "no time-local cycle that makes a
ball several times likelier for a couple of hundred draws" — not "no cycle".

## The predictors, walk-forward

Nine configurations, fixed before any replay (`model.py`), pick for night t built from nights < t:
- `lhp-W{64,128,256}-K{1,3}` — time-local harmonic projection: the K strongest spectral peaks of the
  last W draws of each indicator, refitted by least squares and extrapolated one draw ahead;
- `ar-5`, `ar-20` — one pooled autoregression for all balls (all numbers) of a machine;
- `sum-tilt` — the Korean study as a rule: an AR(20) forecast of the next sum tilts the numbers high
  or low, and of the next Súper Balota (as a number) tilts the balls.

Development, nights 401–700, both machines (600 machine-nights). Chance: top-2 0.125, ball rank 8.5,
top-5 0.5814, main rank 22.

| Config | top-2 (z) | ball rank (z) | top-5 mains (z) | main rank (z) |
| --- | --- | --- | --- | --- |
| lhp-W64-K1 | 0.112 (−0.99) | 8.71 (+1.12) | 0.577 (−0.17) | 21.83 (−0.78) |
| lhp-W64-K3 | 0.105 (−1.48) | 8.40 (−0.51) | 0.588 (+0.25) | 21.93 (−0.33) |
| lhp-W128-K1 | 0.112 (−0.99) | 8.68 (+0.95) | 0.565 (−0.59) | 21.80 (−0.92) |
| **lhp-W128-K3** | 0.137 (+0.86) | 8.53 (+0.14) | 0.645 (+2.29) | 21.77 (−1.06) |
| lhp-W256-K1 | 0.122 (−0.25) | 8.52 (+0.12) | 0.592 (+0.37) | 21.92 (−0.40) |
| lhp-W256-K3 | 0.113 (−0.86) | 8.51 (+0.04) | 0.580 (−0.05) | 22.18 (+0.84) |
| ar-5 | 0.120 (−0.37) | 8.56 (+0.33) | 0.542 (−1.43) | 22.21 (+0.99) |
| ar-20 | 0.130 (+0.37) | 8.48 (−0.09) | 0.567 (−0.53) | 21.85 (−0.70) |
| sum-tilt | 0.117 (−0.62) | 8.58 (+0.42) | 0.628 (+1.69) | 21.74 (−1.19) |

Thirty-six z's, largest +2.29 — what the largest of 36 fair z's looks like. By the rule fixed in
advance (z of hits minus z of rank, machines pooled) the choice was `lhp-W128-K3` for balls and mains.

**Confirmation, nights 701–859, once (318 machine-nights):** top-2 0.1038 (z −1.14), ball rank 8.68
(+0.71), top-5 0.5692 (−0.32), main rank 22.20 (+0.69). The +2.29 went to −0.32. Noise.

**Second and last look at 701–859** (rule written before it, `results/second-look-rule.txt`):
`sum-tilt` on the Revancha mains, because of follow-up 2 and its development figures on that machine
(top-5 0.673, z +2.34; rank 21.15, z −2.78; Baloto +0.05 / +1.10). Result: top-5 0.616 (z +0.65),
rank 21.89 (z −0.27). The rule asked for rank z ≤ −1.0; not met, so `predict.py` was not changed.
All 459 walk-forward Revancha nights together: rank 21.41 (z −2.41), one cell of 72
(Bonferroni |z| > 3.4), on one machine of two.

Planted-signal check of the frozen rule: on the 41 % cycle above it hits the top 2 on 18.0 % of
nights (z +5.8 over 1 200); on the 31 % cycle, 12.2 %. It works when there is a large cycle to work on.

## Things tried: 44

30 headline scan statistics (91 with sub-statistics) + 3 follow-ups + 9 predictor configurations
(36 pooled z's) + 2 looks at the confirmation window (4 and 2 metrics).

## What `predict.py` does

`lhp-W128-K3`, frozen. For each machine and each of its 16 balls and 43 numbers: the 0/1 indicator
over the last 128 draws, mean removed; Hann periodogram zero-padded ×4; the three strongest local
peaks with period between 2 and 64 draws; least-squares refit of those three sinusoids on the
untapered window; value projected to the next draw; rank by that value. numpy only, no parameter
files, deterministic, 0.2 s a call. It reproduces the confirmation figures above exactly and gives
the same rankings as `model.py` on 318 of 318 machine-nights.

Interpreter: `/tmp/claude-0/s/310785808759/scratchpad/challenge/venv/bin/python`.

## Forecast for the lockbox

Chance, on all four metrics. With 300 machine-nights: top-2 0.125 ± 0.019, ball rank 8.5 ± 0.27,
top-5 mains 0.581 ± 0.039, main rank 22.0 ± 0.30 (one sd). I expect every |z| under 2 and no sign to
repeat between the two machines. If the coordinator wants to score a side hypothesis that is not in
`predict.py`: `model.tilt_scores` on the Revancha mains; my forecast for it is the same — main rank
22.0 ± 0.43 on 150 draws.

## Registry lines this closes

- *Wavelets / time-localised spectra* — TESTED: short-time Fourier max 23.5 against fair median 20.4
  (p = 0.19), Morlet max 15.1 against 17.2 (p = 0.99, i.e. low), 118 series, both machines.
- *Sum series (Korean study)* — TESTED: strongest lag Revancha odd-count lag 13, r = −0.113,
  p = 0.15; strongest frequency period 2.63 draws, p = 0.67; as a rule, main rank z −1.19 (dev),
  Revancha −2.78 then −0.27.
- *Cross-spectra, calendar in real time, drifting frequencies* — TESTED: p = 0.46–0.76, 0.42–0.46,
  0.94. Watch items without direction: twin-series coherence too low (p ≈ 0.002 lower tail,
  ≈ 0.1 corrected); Baloto ball 10 by weekday (5/32, 12/414, 34/413).

## Files

`scan.py` (all scans, `real` / `mc`), `pvals.py`, `extras.py`, `selftest.py`, `model.py`, `wf.py`
(`dev` / `confirm`), `predict.py`, `results/` (`real.json`, `mc_101.json`, `mc_202.json`,
`pvals.json`, `dev.log`, `confirm.json`, `extras.log`, `selftest.log`, `second-look-rule.txt`).
