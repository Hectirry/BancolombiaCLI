# Researcher N — pretrained models the registry had not tried

**Result: a clean null.** No pretrained model beats the constant 1/16 (or 5/43) on the design nights.
`predict.py` is frozen on the candidate the pre-registered rule picked (a small language model reading the
draws in context). My forecast for the lockbox is chance on all four metrics.

Interpreter: `/tmp/claude-0/s/310785808759/scratchpad/challenge/N/venv/bin/python`
(Python 3.12, torch 2.16 CPU, chronos-forecasting 3.0.0, tabpfn 10.5.0, transformers 5.27.1).

## The idea

Models trained on this dataset overfit it (registry: LSTM, GRU, Transformer, boosting — all null, log loss
worse than constant). Pretrained models need no training here, so that failure mode is closed. If the draws
had any structure a general-purpose forecaster recognises (trend, cycle, burst, hazard), these would be the
tools to see it. Three families, six configurations, one equal-weight ensemble:

| # | Candidate | What it reads |
| --- | --- | --- |
| 1 | Chronos-Bolt tiny, indicator | each ball's / number's 0-1 series over the whole history; score = mean of the nine quantile forecasts for the next night |
| 2 | Chronos-Bolt tiny, rolling count | the same, on the count over the last 32 nights (balls) / 16 nights (mains) |
| 3, 4 | Chronos-Bolt small | as 1 and 2 |
| 5 | TabPFN v2 (open weights) | 8 lag features per (night, item): absence, previous gap, frequency over 10/50/200, all-time rate, the other machine's absence and frequency over 50; context = 2 000 random past rows, both machines pooled, refit every 25 nights, 2 estimators |
| 6 | distilgpt2 in context | balls: the last 200 balls as number tokens, next-token probability of ` 1`..` 16`. Mains: the last 60 draws, each in a fixed pseudo-random order, next-token probability of ` 1`..` 43` (the first number of a randomly ordered draw is uniform over the five drawn, so this is the marginal) |
| 7 | Rank average of 1–6 | equal weights |

Every parameter and the selection rule were written in `PREREG.txt` before any dev number was read.
Walk-forward throughout: the score for night t uses nights before t only. z is against the exact chance
moments (top-2: binomial 1/8; ball rank: mean 8.5, var 21.25; top-5 mains: hypergeometric mean 25/43; mean
rank of the drawn mains: 22, var 27.87), signed so that **+ is good**. Those moments hold for any predictor
on a fair machine, so they are the fair-machine baseline without a Monte Carlo.

Not run: TabPFN v2.5 / v2.6 / v3 / v3.5 are licence-gated (browser acceptance by the account holder), so I
used the open v2 weights and left the gate alone. Chronos-2 (multivariate) and TimesFM were not run for
time; Chronos-Bolt already turned out to be a "hot numbers" rule (below), and they are the same kind of
model.

## Development, nights 401–700 (600 machine-nights, both machines pooled)

| # | Top-2 balls (75.0 expected) | Ball rank (8.5) | Top-5 mains (0.5814) | Main rank (22) | Log loss balls (ln 16 = 2.7726) | Log loss mains (ln 43 = 3.7612) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 Chronos tiny / indicator | 59, z −1.98 | 8.978, z −2.54 | 0.5683, z −0.47 | 22.353, z −1.64 | 2.9521 | 3.8429 |
| 2 Chronos tiny / rolling | 68, z −0.86 | 8.760, z −1.38 | 0.5467, z −1.25 | 22.492, z −2.28 | 3.7753 | 4.6148 |
| 3 Chronos small / indicator | 62, z −1.60 | 8.463, z +0.19 | 0.5733, z −0.29 | 22.304, z −1.41 | 2.9935 | 3.8779 |
| 4 Chronos small / rolling | 67, z −0.99 | 8.803, z −1.61 | 0.5667, z −0.53 | 22.491, z −2.28 | 4.4764 | 4.8591 |
| 5 TabPFN v2 | 70, z −0.62 | 8.512, z −0.06 | 0.6200, z +1.39 | 21.789, z +0.98 | 2.7755 | 3.7616 |
| 6 distilgpt2 | 75, z 0.00 | 8.443, z +0.30 | 0.6200, z +1.39 | 21.769, z +1.07 | 4.1485 | 5.1492 |
| 7 rank average | 71, z −0.49 | 8.670, z −0.90 | 0.5667, z −0.53 | 22.309, z −1.43 | — | — |

- **Log loss: every model is worse than the constant.** Mixing each model with the uniform,
  (1 − λ)·uniform + λ·model, the best λ on these nights is **0** for five of the six. TabPFN is the
  exception by a hair (mains λ = 0.5: 3.7609 against 3.7612); on 701–859 that same λ gives 3.7618, worse.
- TabPFN is the only one that knows it knows nothing: its probabilities are almost flat (within 0.003 nats
  of the constant). The language model pays 1.4 nats for its confidence, Chronos 0.2 to 1.7.
- The most extreme single cell: Chronos tiny / indicator on Revancha, top-2 20 hits in 300 (z −3.06, exact
  one-sided p = 0.0007). It is one of 56 machine × metric × candidate cells (threshold 3.32) and it reversed
  on the next 159 nights (26 hits against 19.9, z +1.47).

**Selection by the pre-registered rule** (largest top-2 z + rank z for balls; largest top-5 z + main-rank z
for mains): distilgpt2 for both, +0.30 and +2.46.

## Confirmation, nights 701–859 (318 machine-nights), looked at once for the chosen pair

| | Top-2 balls (39.8 expected) | Ball rank | Top-5 mains | Main rank |
| --- | --- | --- | --- | --- |
| distilgpt2, pooled | 31, z −1.48 | 8.761, z −1.01 | 0.6164, z +0.91 | 22.076, z −0.26 |
| Baloto | 18/159, z −0.45 | z −1.28 | z +0.18 | z −0.14 |
| Revancha | 13/159, z −1.65 | z −0.15 | z +1.11 | z −0.23 |

The dev sum of +2.76 became −1.84. Frozen as it stood.

## After the freeze (descriptive only; `posthoc.py`, nothing fed back)

Sum of the four z, development → confirmation, per candidate: Chronos tiny/indicator −6.63 → +2.94; tiny/
rolling −5.78 → +2.71; small/indicator −3.11 → +2.83; small/rolling −5.41 → +3.12; TabPFN +1.69 → −4.77
(its top-5 mains went from z +1.39 to z −2.29); distilgpt2 +2.76 → −1.84; rank average −3.36 → +1.43.
**All seven changed sign.** Over all 918 machine-nights (401–859) the largest |z| among the 28 pooled
cells is +1.66 (distilgpt2 top-5 mains, 0.6187 against 0.5814 — and that is the cell it was selected on)
against a Bonferroni threshold of 3.12; the next are −1.47 and −1.37.

What the models actually do (Spearman with lag features, dev nights):
- **Chronos-Bolt on a 0/1 series is a "hot" rule**: its forecast correlates +0.73 with the all-time rate,
  +0.45 with the count over the last 50, −0.43 with absence. On the rolling count it is "hot over the
  window" (+0.74 with f50 for balls, +0.76 with f10 for mains). The foundation model re-derives a rule that
  is already in the registry.
- **TabPFN** leans faintly cold (absence +0.07, f10 −0.07 to −0.10): nothing.
- **distilgpt2** tracks none of the lag features (|ρ| ≤ 0.08). It has tastes: it avoids repeating the last
  ball (the previous night's ball is in its top 2 on 3.9 % of Baloto nights and 5.4 % of Revancha nights
  against 12.5 %) and it prefers some number tokens (24, 28, 4, 9, 3; mains score falls with the size of
  the number, ρ = −0.12). That is prior from text, not evidence from draws.

## Things tried

7 candidates × 2 targets = **14** selections on the development nights, each read on 4 metrics; one look
at the confirmation nights for the chosen pair; then the descriptive tables above. Nothing was tuned: no
parameter was changed after its first run. (Candidate 4 crashed at start on an API keyword and was rerun
with the same parameters; it sends the 118 series in one call instead of four, which reproduces the stored
scores of candidates 1 and 2 to 1e-6.)

## What `predict.py` does

Loads distilgpt2 from `./hf` (offline, one thread), writes the last 200 Súper Balotas of each machine as
tokens and ranks the sixteen by next-token probability; writes the last 60 draws in a fixed order and
ranks the 43 numbers the same way. Ties are broken by a fixed function of the history length. No file in
the directory was derived from any draw. 4.5–4.9 s per call on one core; two calls give identical output;
given nights 1..i it reproduces the walk-forward ranking exactly (checked at i = 450, 600, 700, 800, 858:
`check_predict.txt`); works with the proxy pointed at a dead port and from another working directory.

## Forecast for the lockbox (150 nights × 2 machines)

Chance. Top-2 balls 37.5 ± 5.7 hits of 300; ball rank 8.5 ± 0.27; top-5 mains 0.581 ± 0.039 a draw; mean
rank of the drawn mains 22 ± 0.30. I expect each z inside ±2 and no sign to be predictable — including
the +1.66 on top-5 mains, which I expect to fall back to zero.

## Files

`PREREG.txt` (rule, written first) · `common.py` (metrics) · `wf_chronos.py`, `wf_tabpfn.py`, `wf_lm.py`
(walk-forwards) · `features.py` · `choose.py` → `dev_table.txt`, `confirm_table.txt` · `posthoc.py` →
`posthoc.txt` · `check_predict.py` → `check_predict.txt` · `freeze_tabpfn.py` (only for the unused TabPFN
backend) · `scores_*.pkl` (every score of every candidate, nights 401–859).
