# A council of the five blind-challenge models

Archived run of 2026-12-30. Not part of the CLI; nothing here changes `super`.

The owner asked for the night's numbers "using all your potential to do this in
a different way". The five frozen models of `experiments/challenge/` had only
been scored one by one. `council.py` lets them vote together: equal weights,
both draws, distinct balls, disjoint numbers, typical amplitude. The rule was
committed (b9643e1) before its replay was run.

Replay, 152 nights the models never saw when they were built (2026-01-10 to
2026-12-28), two tickets with Revancha:

| Measure | Result | Chance | z |
| --- | --- | --- | --- |
| Nights with the ball | 41 | 35.6 | +1.03 |
| Numbers, first ticket, a draw | 0.5888 | 0.5814 | +0.19 |
| Numbers, second ticket, a draw | 0.5789 | 0.5814 | −0.06 |

Inside noise. M and N were already known to have done well on those nights
(+1.83 and +1.48 on the ball), so the +1.03 is not fresh evidence for them.
The pair is worth what any pair with distinct balls is worth: 23.44 %.

First use, 2026-12-30: 04 12 19 27 35 + 04 and 14 17 18 28 39 + 08, family
`council/five-models`.

## Does the automatic ticket avoid winning numbers? (`tiers.py`)

The owner's hypothesis that evening. A quick pick is sold before the balls are
drawn, so it cannot know them; and if it steered away from winners, the high
tiers would have fewer winners than the low ones imply. 1 817 draws of both
machines, 2018-11-10 to 2026-12-28: 35 jackpots against 36.5 by chance, 569
five-number tickets against 547.9, 6 894 against 6 940.1 with four and the
ball; every tier within 5 % of chance, every tier from 4+S down within 1.1 %.
(z is overstated in the big tiers: players share favourite numbers, so winners
come in clumps. "4" shows +3.20 on a difference of 1 %, and it is an excess.)
Limits: the operator does not publish how many tickets are automatic, nor their
generator, so this is a test of all tickets together.

    bun experiments/genetic/export.ts <history.json> --since 2018-01-03
    python3 -I experiments/council/council.py replay <history.json> <models dir> <out.json>
    python3 -I experiments/council/council.py ticket <history.json> <models dir> 2 --balls "…" --avoid "…"
    python3 -I experiments/council/tiers.py
