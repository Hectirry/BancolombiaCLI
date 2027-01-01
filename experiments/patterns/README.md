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
