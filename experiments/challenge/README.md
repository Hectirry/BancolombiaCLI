# A blind challenge: five research lines, one hidden year

Archived run of 2026-12-25. Not part of the CLI; nothing here changes a
recommendation.

On 2026-12-24 the owner gave free rein: experiment, test, imagine different
solutions, look at what others do. The weakness of doing that in-house is that
whoever has read the whole history picks, without meaning to, the tests that
history rewards. So the search was run blind.

## Protocol (`PROTOCOL.md`, handed to every researcher unchanged)

- **Design data**: nights 1–859, 2018-01-03 to 2026-01-07, both machines.
- **Lockbox**: nights 860–1 009, 2026-01-10 to 2026-12-23 — 150 nights, 300
  draws. No researcher saw them.
- Five research agents, one line each, working only on the design data, with
  the whole registry of `CLAUDE.md` as the list of what is already known. Each
  had to hand back a **frozen predictor**: a deterministic program that reads
  a history file and prints, for each machine, the sixteen balls and the 43
  numbers ranked from most to least likely for the next night — plus a report
  with everything it tried and its own forecast for the lockbox.
- A sixth agent did no modelling: it searched the web for how the draw is run,
  how real ball machines have been audited, and what repositories of the last
  two years claim (`submissions/R/REPORT.md`).
- `score.py` then ran each predictor once per lockbox night, giving it only the
  nights before that one, and counted four things against their exact chance
  values (z positive = better than chance):
  the ball in the first two of the ranking (2/16), the mean rank of the ball
  drawn (8.5), the matches of the first five numbers (25/43 a draw), the mean
  rank of the five numbers drawn (22).
- Threshold fixed before any score: five submissions × four pooled measures,
  Bonferroni two-sided 5 % → **|z| > 3.02**.
- Power, stated before any score: over 300 draws "the ball in the first two"
  has a standard deviation of 5.7 hits around 37.5. Only a rule about 40 %
  better than chance could clear the threshold here; a subtler one could not
  be seen in a year of draws by anybody.

## Scores on the lockbox

| Submission | Ball in the first two (37.5 expected) | z | Mean rank of the ball (8.5) | z | Five-number matches a draw (0.5814) | z | Mean rank of the numbers (22) | z |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M — mechanism and schedule | 48 | +1.83 | 7.917 | +2.19 | 0.6933 | +2.84 | 21.961 | +0.13 |
| T — time and frequency | 30 | -1.31 | 8.587 | -0.33 | 0.6067 | +0.64 | 22.063 | -0.21 |
| I — information theory | 40 | +0.44 | 8.587 | -0.33 | 0.5533 | -0.71 | 21.941 | +0.19 |
| E — automated rule search | 40 | +0.44 | 8.423 | +0.29 | 0.5600 | -0.54 | 22.387 | -1.27 |
| N — pretrained models | 46 | +1.48 | 8.407 | +0.35 | 0.5667 | -0.37 | 22.175 | -0.57 |
| control: most drawn first | 33 | -0.79 | 8.533 | -0.13 | 0.4600 | -3.08 | 22.773 | -2.54 |
| control: random order | 33 | -0.79 | 8.933 | -1.63 | 0.6167 | +0.90 | 21.777 | +0.73 |
| planted bias, most drawn first | 58 | +3.58 | 7.360 | +4.28 | 0.5900 | +0.22 | 21.722 | +0.91 |

| Per machine (z) | Baloto: first two | ball rank | five numbers | number rank | Revancha: first two | ball rank | five numbers | number rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M | +1.79 | +1.63 | +1.77 | -0.47 | +0.80 | +1.47 | +2.25 | +0.65 |
| T | -1.17 | +0.35 | +0.21 | -0.47 | -0.68 | -0.81 | +0.69 | +0.17 |
| I | +0.56 | -0.67 | -0.50 | +0.51 | +0.06 | +0.21 | -0.50 | -0.24 |
| E | +0.06 | +0.35 | +0.33 | -0.27 | +0.56 | +0.05 | -1.10 | -1.53 |
| N | +1.05 | +0.34 | -0.98 | -1.69 | +1.05 | +0.16 | +0.45 | +0.88 |

Controls: the scorer was run on the real lockbox with two rankings that carry
no idea (each machine's most drawn first; a random order), and on a simulated
history with a planted bias — ball 7 at 15 % instead of 6.25 % and number 13
twice as likely (`planted.py`) — with the most-drawn-first ranking. The planted
ball is found at once (z +3.58 and +4.28). The planted number is a small thing
for a five-number measure, and in those 300 simulated draws it came out 53
times against the 65 or so its weight gives (35 by chance): +0.22.

## What each line found (their own reports are in `submissions/`)

- **M — mechanism and schedule.** 143 tests on the design nights (weekday, day
  of month, draw number modulo small periods, what the twin machine drew the
  night before, mixtures, drift); smallest p 0.004 against 0.00035. The
  strongest went into the predictor: "Baloto avoids the numbers Revancha drew
  the night before" (overlap 0.514 against 0.581, z −2.90; the other direction
  +0.81). Its own walk-forward on nights 401–859 was below chance, and every
  one of its seven configurations changed sign between its two windows.
- **T — time and frequency.** Short-time Fourier, Morlet wavelets, chirps,
  Lomb–Scargle in calendar time, the sum series of a Korean study: smallest of
  30 headline p-values 0.025. Predictor: the three strongest spectral peaks of
  the last 128 draws, projected one draw ahead.
- **I — information theory.** Permutation entropy, recurrence, the NIST
  battery on exactly fair bit streams, PPM-C, LZ78, deeper context trees,
  lagged mutual information: 91 + 30 + 120 + 192 tests, nothing past its
  threshold. One watch item, the runs test on the coded main numbers (z +2.35
  and +2.24, too many alternations on both machines) — it did not repeat on
  the lockbox (−0.51, −0.51) nor on the 2017 nights (−0.50, −1.11).
- **E — automated rule search.** 40 648 distinct rules over 161–163 past-only
  features, a recipe written before the first run. A rule's skill on nights
  401–700 says nothing about 701–859 (rank correlation −0.13, fair 0 ± 0.10,
  planted effect +0.85), nor about the twin machine (−0.17, −0.29). An
  evolutionary search reaches z ≈ 6 on its own nights and 6.4 ± 0.5 on a fair
  machine.
- **N — pretrained models** (no training on these draws, so nothing to
  overfit): Chronos-Bolt tiny and small on two encodings, TabPFN v2 on lag
  features, distilgpt2 reading the draws in context, their rank average.
  Every one has a worse log loss than the constant 1/16; Chronos fed a 0/1
  series re-derives the "hot" rule (ρ = +0.73 with the all-time rate); all
  seven changed sign between its two windows. Its rule, fixed in advance,
  selected distilgpt2. Model weights are not archived (2.4 GB); the code and
  the frozen TabPFN context are.

## Reading

- **No submission clears 3.02.** Four of the five sit where their own authors
  said they would: chance.
- **M is the exception to look at, and it does not hold.** Five-number matches
  0.6933 a draw (z +2.84), ball rank +2.19, first two +1.83 — on both
  machines. Scored with the same program from night 401 (`results/M-from-401.json`,
  1 218 draws): five-number matches **0.5813** against 0.5814, first two +0.67,
  ball rank +0.99. The 918 draws before the lockbox were at −1.63 on the very
  measure that reads +2.84 after it. A rule with skill does not spend eight
  years below chance and one above.
  Its mean rank of the numbers drawn is +0.13: the ranking as a whole knew
  nothing, its first five were lucky. Among twenty pooled cells the largest
  reaches 2.84 in about one fair challenge in twelve.
- **The lockbox year was an odd year for the most drawn numbers.** The
  most-drawn-first control scored −3.08 on the five-number measure — past the
  threshold, in the wrong direction, for a ranking with no idea in it. That is
  the same fact as the evenness on the watch list (`experiments/dispersion/`):
  in 2026 the numbers that were ahead fell behind. It does not explain M,
  whose ranking is unrelated to that order (rank correlation +0.001 over 60
  lockbox rankings; T −0.001, E +0.070, I +0.023).
- **What the five lines agree on** is the frame the registry already had:
  whatever is found on one stretch of nights is gone on the next, and what
  works on one machine does not on its twin. E measured exactly that, on
  40 648 rules at once.
- So the working hypothesis stands — the draws are exchangeable — and the only
  thing that moves the probability of a hit is coverage.

## Caveats

- The lockbox was hidden from the researchers, not from the coordinator, and
  its nights are part of the history every earlier test of the registry used:
  it is blind for these five submissions and for nothing else.
- The web researcher saw the latest result while reading baloto.com and read
  metadata of the dataset; it produced no predictor.
- The histories the predictors read carried one wrong number in one 2021 draw,
  found the same day (`experiments/official-crosscheck/`). No lockbox night is
  affected.
- The predictors stay frozen. `score.py` takes a starting night, so any of
  them can be scored on the draws still to come without touching it.

## Reproduce

```sh
bun experiments/genetic/export.ts all.json --since 2018-01-03    # the history the challenge used
python3 -I score.py M <python> submissions/M/predict.py all.json results/M.json 859 2
python3 -I table.py
```

`<python>` needs numpy and scipy for M, T, I and E; N needs torch,
chronos-forecasting, tabpfn and transformers plus the model weights.
Files: `PROTOCOL.md`, `score.py`, `table.py`, `planted.py`, `baselines/`,
`submissions/<line>/` (code, report and result files of each researcher;
their `.log` files are left out by the repository's `.gitignore`, and the
largest outputs are gzipped), `results/` (the scores).
