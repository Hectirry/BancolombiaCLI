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

## On the real draws (`results.json`)

Baloto 1 085 draws, Revancha 1 030, to 2026-12-30; 20 000 fair histories.

| Never drawn | Baloto | Revancha | Both machines | Fair (both) | Fair histories as extreme (both) |
| --- | --- | --- | --- | --- | --- |
| Pairs, of 903 | 0 | 0 | 0 | 0.0 | — |
| Triples, of 12 341 | 5 069 (fair 5 121.1 ± 36.9; 8.0 % as few) | 5 366 (5 354.7 ± 36.9) | 2 188 | 2 222.0 ± 36.4 | 17.9 % as few |
| Quadruples, of 123 410 | 118 109 (118 102.4 ± 11.2) | 118 381 (118 365.8 ± 10.5; 8.3 % as many) | 113 316 | 113 275.0 ± 20.9 | 2.7 % as many |

Whole quintets: 2 113 different ones drawn out of 962 598 (0.22 %), repeated
twice against 2.32 expected. Number × ball board: Pearson 518.1 (Baloto)
and 570.7 (Revancha) against 570 ± 32 with the balls shuffled among the draws
(p = 0.95 and 0.49); empty cells 0 and 1 against 0.2 and 0.4.

| Walk-forward, 630 nights, one ticket on both draws | Numbers a draw (0.5814) | Three or more (9.5 expected) | Ball (78.8 expected) | Ticket changed |
| --- | --- | --- | --- | --- |
| Never hit | 0.5889 (z +0.39) | 9 | 82 (z +0.38) | 37 nights |
| Most hit | 0.5770 (z −0.23) | 7 | 68 (z −1.25) | 42 nights |

The fleet, 156 nights of two tickets with distinct balls and Revancha (36.6
nights with the ball expected): the best of 1 000 fair players shows 54
nights, of 100 000 shows 61, of a million 64 (41 % of nights) in half of all
fair years.

## Reading

- As predicted: nothing. The smallest share of the eleven cells is 2.7 %
  against 0.45 %, and no rule nears 2.50. The leans are the ones the registry
  already holds: Baloto's triples and board on the even side (the evenness
  watch item), the quadruples on the repeated side (the fresh agent's "479
  pairs of draws share four numbers against 440").
- There is no zone of the board without holes, at any size where the history
  has had the shots to make one. Where it has not — 99.78 % of the quintets
  have never come out — the absence is the number of shots, not armour:
  Wald's argument needs planes that were shot at.
- Playing where the holes are missing is the cold strategy one level up, and
  it lands where the cold strategy did.
- The survivors are in the fleet. With `bias`'s median of 323 806 tickets a
  draw, chance alone hands Baloto about 3.3 jackpots and 3.5 million prizes
  of some kind a year; every one of those players has a method, and the best
  record among a million of them is 41 % of nights with the ball against
  23.4 %. A story of a method that worked is a plane that came back.
- What has been beaten, in the documented cases, was never the balls: prize
  rules that made a ticket worth more than its price (Cash WinFall's
  roll-down, 2005–2012; Mandel's purchase of nearly every combination,
  Virginia 1992), a readable ticket (Srivastava's scratch cards, 2003), a
  biased wheel watched for thousands of spins (García-Pelayo), and fraud from
  inside (Pennsylvania 1980, Tipton 2010). Baloto has no roll-down, draws
  with balls from at least five sets, and its history is flat; the only thing
  left from that list is coverage, which is rule 2.
- A press figure read the same way (Portafolio, 2018-05-28): bets are about
  half automatic and half chosen, and 70 % of winners played automatic. Per
  ticket the chance is the same. Chosen tickets pile onto the same popular
  combinations (`bias`: 1–31 played 1.27 times as often as 32–43), so they
  cover fewer different combinations and win together or not at all; the
  figure is the crowd's shape, the payout side, and no reason to prefer
  either kind for hitting (`experiments/council/tiers.py`).

`chart.ts` draws `impactos.png` for the owner: how often every number and
every ball has come out over both machines, inside the band a fair machine
leaves.

    bun experiments/wald/chart.ts <out.html>
