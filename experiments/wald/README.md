# Wald's question: where are the holes missing?

Archived run of 2026-12-31. Not part of the CLI; nothing here changes `super`.

The owner asked for "a dispersion analysis, like the one of the planes that
came back from the Second World War, so that we think differently about what
has worked". That is Abraham Wald's survivorship argument (1943): the
returning bombers showed where a plane can be hit and still fly, so the armour
belonged where they had no holes — the planes hit there were the ones that
did not come back.

`wald.ts` asks it of Baloto in two ways.

1. **The board.** Every draw "hits" ten pairs, ten triples and five
   quadruples of numbers. Does the history leave more combinations untouched
   than a fair machine would (a blind zone), or fewer (a machine that evens
   itself out)? Does a ball avoid some numbers (the 688 cells of number ×
   ball)? And does a ticket built from the combinations that were never hit —
   or from the most hit ones — match more on the following nights
   (walk-forward from the 401st night, one ticket on both draws)?
2. **The fleet.** How good does the best of K players look after a year when
   each of them has exactly the chance of the coverage bought?

## Written before the real draws were read

The script was debugged on simulated machines only (`--fair`, `--planted`)
and committed with this section before its first run on the real history.

- Fair machines (seeds 1, 2, 3): every count inside the band; the two rules
  between z −1.18 and +0.80 on the numbers, −1.37 and +0.61 on the ball.
- A machine with a blind zone (draws with three or more numbers up to 14
  drawn again half of the time, seeds 7 and 8): never-drawn triples over both
  machines 2 289 and 2 337 against 2 222.8 ± 36.9 (3.9 % and 0.2 % of fair
  histories), and the never-hit ticket walks into the zone and matches 0.5008
  and 0.5190 a draw (z −4.20, −3.25). Drawn again four times in five: z −7.25
  and −4.98. So a null on the real draws is a finding, not blindness.
- **Expected on the real draws:** nothing. Never-drawn counts inside the fair
  band, with one known lean: the single counts are too even (the registry's
  watch item), and even counts leave slightly fewer pairs and triples
  untouched, as `experiments/audit/` found for pairs. Both rules inside ±2.
  Thresholds: 9 count cells (3 sizes × 3 groupings) and 2 boards, Bonferroni
  0.05/11 = 0.0045 one-sided share; 4 rule cells, |z| > 2.50.

    bun experiments/wald/wald.ts --sims 20000 --out experiments/wald/results.json
