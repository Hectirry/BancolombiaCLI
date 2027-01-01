# Patterns in the combinations that did come out

Archived run of 2026-12-31 / 2027-01-01. Not part of the CLI; nothing here
changes `super`.

After the Wald analysis (`experiments/wald/`, what never came out) the owner
asked for the other side: "review the hits, the probable combinations —
whether there are patterns in the combinations, in the groups; review it in a
different way, with different thinking", and then "which statistical models
can reinforce that analysis". Two things were set up, both before any new
figure was read.

1. **A battery of models built for finding groups** (`patterns.py`), every
   cell compared with fair machines drawing on the same dates:

   | Model | What it would catch |
   | --- | --- |
   | Shapes: exact law of six familiar templates from all 962 598 quintets | a machine that prefers a kind of combination |
   | Typical class: the "probable combinations" as a class | typical-shaped tickets matching more |
   | Spectrum: principal components of the draw × number matrix | a large group of numbers that travel together or avoid each other |
   | Mining: most and least drawn pair, most drawn triple, triples drawn four times or more | a small club, with the multiple comparisons priced in |
   | Distance: the 42 distances between two numbers of a draw | neighbours in the loading rack, "same remainder" habits |
   | Carry-over: previous draw, two before, other machine the same night and the night before, numbers and neighbours | memory between draws and between machines |
   | Twins: pairs of draws sharing three and four numbers | draws that resemble each other |
   | Latent classes: two hidden kinds of draw, by EM | ball sets with different habits |

2. **Two blind pattern hunters** (`hunters/`): `Explore` agents, which do not
   carry this repository's instructions, each with its own lens (groups inside
   the combinations; what the physical routine of the draw would leave) and
   only the draws up to 2024-11-30. Each hands in at most five claims as code
   and a ticket picker; `score_claims.py` runs them on the 600 draws after
   that date, which they never saw.

## Written before the real draws were read

`patterns.py` was debugged on simulated machines only and committed with this
section before its first run on the real history.

- Fair machine (seed 1): 33 cells, smallest p 0.020, one below 0.05.
- Planted club (six numbers; draws with fewer than two of them drawn again
  half of the time): most drawn pair 55 against 40.3 ± 2.2, all 42 distances
  65.9 against 37.2 ± 8.4. At a third of the time: most drawn pair 47. The
  spectrum does not see a club of six; it is there for large groups. `--power`
  gives the detection rates with the real run.
- **Expected on the real draws:** no cell below the Bonferroni threshold
  (0.05/33 = 0.00152). Leans that earlier looks at overlapping statistics
  make likely, and which would therefore not be news: "two draws before, same
  numbers" low (Baloto's lag-2 shortage, z −2.63 on Baloto alone); "other
  machine, night before" low (Baloto after Revancha, z −2.32); "pairs of
  draws sharing four" high (479 against 440); the pair extremes on the even
  side. Two to four cells below 0.05.

    bun experiments/naive/export.ts <sorteos.csv>
    python3 -I experiments/patterns/patterns.py <sorteos.csv> --power --out experiments/patterns/results.json

## Results (2027-01-01)

### The battery, on the 2 115 real draws

5 000 fair histories on the same dates (1 000 for the latent classes), seed 7;
full output in `results.json`.

**33 cells, none below 0.05** (a fair machine gives about 1.7), against a
threshold of 0.00152. The prediction said two to four: the leans it named are
there, with the signs it named, and smaller than expected once both machines
are pooled.

| Cell | Real | Fair machine | z | p |
| --- | --- | --- | --- | --- |
| Pairs of draws sharing four numbers | 481 | 441.1 ± 21.1 | +1.89 | 0.063 |
| Shared with the draw two before | 0.5547 | 0.5814 ± 0.0149 | −1.79 | 0.076 |
| Triples drawn four times or more | 1 129 | 1 174.7 ± 26.0 | −1.76 | 0.087 |
| Pairs of draws sharing three numbers | 16 119 | 16 328.1 ± 126.9 | −1.65 | 0.111 |
| Different final digits (χ²) | 8.19 | 4.35 | — | 0.109 |
| Other machine, night before | 0.5634 | 0.5817 ± 0.0150 | −1.22 | 0.232 |
| Largest eigenvalue, both machines | 1.294 | 1.281 ± 0.014 | +0.90 | 0.354 |
| Most drawn pair | 40 | 40.3 ± 2.1 | −0.15 | 1.00 |
| Least drawn pair | 10 | 9.7 ± 1.3 | +0.24 | 1.00 |
| Most drawn triple | 8 | 8.8 ± 0.8 | −0.99 | 0.81 |
| All 42 distances (Σz²) | 42.2 | 36.8 ± 8.2 | +0.66 | 0.476 |
| Two kinds of draw, both machines (nats gained) | 10.6 | 8.2 ± 3.0 | +0.80 | 0.206 |

(The z of the final-digits cell means nothing: a fair history with one draw
of five numbers ending alike — three quintets in 962 598 — scores 150 on it.
Its p is by Monte Carlo and stands.)

**Shapes.** Share of the draws against the exact share of all quintets:

| | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Odd numbers | 2.7 (2.1) | 13.7 (13.7) | 31.7 (31.9) | 33.1 (33.6) | 15.9 (16.0) | 2.8 (2.7) |
| Numbers up to 21 | 3.2 (2.7) | 15.7 (16.0) | 32.7 (33.6) | 32.6 (31.9) | 14.3 (13.7) | 1.6 (2.1) |
| Tens-blocks touched | — | 0.1 (0.1) | 8.0 (8.8) | 49.6 (48.5) | 38.5 (38.9) | 3.8 (3.7) |
| Consecutive pairs | 58.8 (59.8) | 35.1 (34.2) | 5.8 (5.7) | 0.3 (0.3) | 0.0 (0.0) | — |
| Different final digits | — | 0.0 (0.0) | 0.7 (0.5) | 13.5 (12.2) | 50.0 (49.3) | 35.8 (38.0) |

**The "probable combinations".** The typical-shaped quintets (two or three
odd, two or three up to 21, three or more tens-blocks, at most one
consecutive pair, sum in the middle three fifths) are 31.3 % of the 962 598
and were 30.6 % of the draws (z −0.64). A ticket of that class matched 0.5815
numbers a draw against 0.5814. A shape is common because more combinations
have it; the draw still picks one combination, and inside the larger class
there are proportionally more to pick from.

**Power.** Planted club of six numbers, 20 machines each, same threshold:

| Draws with two or more of the six | Found |
| --- | --- |
| 16.4 % instead of 13.6 % (1.2×) | 0 of 20 |
| 19.0 % (1.4×) | 2 of 20 |
| 23.9 % (1.8×) | 20 of 20 (twins 17, mining 13, shapes 12) |

So "nothing" means no group of that kind coming out together about three
quarters more often than chance. Smaller than that, 2 115 draws cannot say.

### The blind hunters

Both `Explore` agents, both on the session's model, each with only
`diseno.csv` (1 515 draws to 2024-11-30). Each said first whether it carried
the project's instructions: neither did; both report that the harness gave
them five short quotes of the owner's recent requests as background. Reports
unedited in `hunters/P.md` and `hunters/Q.md`; programs as handed in
(`hunters/P.py`, SHA-256 `037530f5…`; `hunters/Q.py`, `d42a6fe7…`, both
checked against the reports).

P (groups) looked at about 235 statistics, Q (mechanism) at about 350. Both
concluded that the draws look like a fair machine and gave no claim more than
an 8 % chance of being real. Working apart, they handed in the same three
leans — which are also the ones the fresh agent of 2026-12-30 and the
challenge's line M had met.

On the 600 draws after 2024-11-30 (`score_claims.py`, 5 000 fair machines):

| Claim | Design draws | Hidden draws | Fair | z | Side |
| --- | --- | --- | --- | --- | --- |
| Same final digit together (P, Q) | 0.852 pairs a draw | 0.828 | 0.798 ± 0.032 | +0.95 | as claimed |
| Baloto avoids the previous night's Revancha (P, Q) | 0.508 shared | 0.589 | 0.581 ± 0.040 | +0.19 | other |
| Súper Balota 11 on Baloto (P, Q) | 70 of 785 (8.9 %) | 14 of 300 (4.7 %) | 6.3 % ± 1.4 | −1.16 | other |
| Counts per block of ten too even (P) | 0.984 | 1.009 | 0.994 ± 0.028 | +0.57 | other |
| Ball's final digit avoids the numbers' (P) | 40.1 % | 41.7 % | 43.1 % ± 2.0 | −0.70 | as claimed |
| 38 and 17 cold (Q) | 0.188 a draw | 0.242 | 0.233 ± 0.018 | +0.50 | other |
| Fewer repeats within 32 draws (Q) | 0.5728 | 0.5824 | 0.5815 ± 0.0050 | +0.17 | other |

Ten claims handed in, seven different: three of ten on the claimed side,
largest |z| 1.16, smallest one-sided p 0.18. Their pickers (both played the
same-final-digit families 1-11-21-31-41, 2-12-22-32-42, 3-13-23-33-43 with
the most drawn balls), 300 hidden nights, two tickets on both draws:

| | Nights with the ball (70.3) | Ticket 1 | Ticket 2 | Three or more (9.0) |
| --- | --- | --- | --- | --- |
| P | 61 (z −1.27) | 0.5850 | 0.5733 | 11 |
| Q | 63 (z −1.00) | 0.5833 | 0.5483 | 9 |

against 0.5814 a draw.

## Reading

- The drawn combinations do have common shapes, and they are the shapes
  chance gives, to the decimal. Playing a common shape buys nothing: the
  class is large because it holds more combinations.
- No group of numbers travels together or avoids each other beyond what 903
  pairs and 12 341 triples show by chance; no draw remembers the one before
  or its twin machine; the draws do not come in kinds.
- What two fresh readers found by looking did not survive draws they had not
  seen. The clearest case is the one the routine ticket used to carry every
  night: ball 11, 70 times in Baloto's first 785 draws and 14 times in the
  next 300.
- The models that were new to the registry: principal components,
  association mining and latent classes (a search found no lottery study
  using them; the published audits are Joe 1993, Genest–Lockhart–Stephens
  2002 and Coronel-Brizio 2008, all already in `experiments/audit/`).
  Out-of-sample scoring of blind readers is the strongest of them, because it
  prices every comparison the reader made without having to count them.

Nothing here changes a recommendation.

    python3 -I experiments/patterns/score_claims.py <sorteos.csv> 2024-12-04 experiments/patterns/hunters/P.py
    python3 -I experiments/patterns/chart.py experiments/patterns/results.json <out.html>
