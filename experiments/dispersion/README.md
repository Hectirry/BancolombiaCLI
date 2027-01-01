# Is the history too even? The "cold numbers" question, measured

Archived evidence for the watch item on over-uniformity in the research
registry of `CLAUDE.md`. Not part of the CLI; nothing here changes a
recommendation.

Seen on 2026-12-25 while testing the scorer of the blind challenge
(`experiments/challenge/`): on the last 150 nights the five most drawn numbers
of each machine matched 0.46 a draw against 0.58 by chance. A history that
ends up too even is the same fact from the other side — whoever was behind had
to catch up — so `dispersion.py` measures both on the real draws and on fair
histories of the same length (five of 43 without replacement, one of 16), and
gives each real figure the share of fair machines that show as much.

1 009 nights a machine (2018-01-03 to 2026-12-23), 20 000 fair pairs of
machines, walk-forward statistics from draw 101.

| Main numbers | Baloto | Revancha | Both | Fair | Fair pairs at least this extreme |
| --- | --- | --- | --- | --- | --- |
| Pearson statistic of the final counts (low = too even) | 23.06 | 27.73 | 25.39 | 37.99 ± 5.82 | 0.8 % |
| Sum of the statistics of blocks of 50 draws | 737.9 | 709.0 | 723.5 | 759.7 ± 25.9 | 7.8 % |
| Mean rank of the drawn numbers, least drawn first | 21.68 | 21.88 | 21.78 | 22.00 ± 0.12 | 3.3 % |
| Five least drawn of the machine, matches a draw | 0.6128 | 0.6128 | 0.6128 | 0.5813 ± 0.0160 | 2.3 % |
| Five most drawn of the machine, matches a draw | 0.5347 | 0.5457 | 0.5402 | 0.5813 ± 0.0159 | 0.5 % |
| Numbers shared with the draw two before | 0.5214 | 0.5789 | 0.5501 | 0.5813 ± 0.0153 | 2.3 % (Baloto alone 0.2 %) |
| **A ticket's view**: five least drawn over both machines, scored on both draws | | | 0.5781 | 0.5811 ± 0.0159 | 43.5 % |
| A ticket's view: five most drawn over both machines | | | 0.5567 | 0.5815 ± 0.0158 | 6.1 % |
| Correlation between the two machines' counts | | | −0.034 | 0 ± 0.153 | 82.8 % |

Súper Balota: nothing. Pearson 12.89 and 12.00 against 15.0 (26.8 % of fair
pairs as even), mean rank 8.45 against 8.50, correlation +0.10 (71 %).

## Reading

- The main numbers of both machines are more even than a fair machine usually
  leaves them: only 0.8 % of fair pairs are as even. Baloto alone was already
  the registry's hint (2.1 % here); Revancha points the same way (9.5 %). The
  statistic has sat on the low side at every checkpoint from draw 100 on
  (z between −0.75 and −1.69), so it is not an accident of one period.
- It is the strongest single figure in the whole study, and it was found by
  looking, among several dozen tests: at 0.8 % it does not clear a Bonferroni
  bar over the registry, and "cold" for the main numbers (z +1.96) and "hot"
  (−2.60) do not clear the 2.97 of the main-number tournament.
- It cannot be played as found. Each machine's cold numbers did well on that
  machine, but the two machines' counts are unrelated (−0.034), and a ticket
  plays both draws with the same five numbers: the five least drawn over both
  machines matched 0.5781 a draw against 0.5811 — nothing.
- No physical cause fits. Unequal balls make counts less even, not more;
  evenness needs draws that remember, and the only trace of memory is Baloto's
  lag 2 (0.2 %, one of six cells; Revancha shows none, lag 1 shows none).
- It does not touch the Súper Balota, which is the objective of `super`.
- Telling 0.61 from 0.58 matches a draw prospectively takes about 1 850
  nights. The history is the test, and it says: watch item.

## What came after, the same day

- `experiments/audit/`: the pair statistic is low on Baloto for the same
  reason and adds nothing of its own — net of the single counts it sits at
  the middle of the fair distribution.
- `experiments/holdout-2017/`: on 73 Baloto nights of 2017 that no tool had
  read, the lag-2 shortage is gone (0.6197 against 0.5814) and the evenness
  neither grows nor dissolves (1.6 % of fair machines as even with those
  nights added, against 2.1 %).
- The runs test of `experiments/challenge/submissions/I/` (too many
  alternations in the coded stream of the main numbers, z +2.35 and +2.24 on
  the design nights) did not repeat on the 150 hidden nights (−0.51, −0.51)
  nor on 2017 (−0.50, −1.11).
- These figures were computed before one number of one Revancha draw was
  corrected (`experiments/official-crosscheck/`); Revancha's Pearson
  statistic is 27.78 after it, not 27.73.

## Reproduce

```
bun experiments/genetic/export.ts all.json --since 2018-01-03   # the history this was run on
python -I dispersion.py all.json results.json 20000 3     # numpy; about 4 minutes
```
