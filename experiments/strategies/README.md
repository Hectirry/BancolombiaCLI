# Strategies players use, each with its record

On 2026-12-26 the owner asked for "other strategies that are being used to
hit, like the random one or the least likely combinations". The random one is
`experiments/random/`. `ticket.ts` holds the ones that read the history:

| Strategy | What it plays | Balls, pair of two (147.0 nights expected) | Numbers, matches a draw (0.5814) |
| --- | --- | --- | --- |
| `frias` | the least drawn over both machines ("cold") | 136 (z −1.03) | 0.5909 (+0.49), 0.6116 (+1.57) |
| `atrasadas` | absent for the most nights from both draws ("due") | 153 (z +0.57) | 0.5702 (−0.58), 0.6061 (+1.28) |
| `recientes` | what came out most recently in either draw — the overdue order reversed | 145 (z −0.18) | 0.5774 (−0.21), 0.6021 (+1.07) |
| `seguidas` | three or more consecutive numbers, the rest and the ball at random | 139 (z −0.75) | 0.6021 (+1.07), 0.5965 (+0.78) |

Walk-forward on 627 nights (2021-10-06 to 2026-12-23), two tickets with
Revancha, every order built from the draws before the night only. All four
are inside noise, like every other way of choosing that has been measured
(CLAUDE.md, research registry). The cold tickets changed on 223 of 626
consecutive nights, the overdue ones on 599, the other two every night.

## The opposite ones (2026-12-26, later the same evening)

The owner asked to look for more strategies "of the opposite kind". What a
search of player guides and of the literature gives, and where each stands
here:

| Opposite of | Strategy | Here |
| --- | --- | --- |
| the most drawn ("hot") | the least drawn ("cold") | `frias` |
| what just came out | the long absent ("due") | `atrasadas` |
| the long absent | what just came out — players avoid numbers that have just won | `recientes` |
| tidy, spread-out tickets | consecutive numbers, which players avoid although 40.19 % of all quintets hold a neighbouring pair and 3.16 % a run of three | `seguidas` |
| choosing at all | a random ticket | `experiments/random/` |
| the rule that is doing best | the opposite of the leader | in the `super` tournament ("contrarian to the leader"): z +0.32 on Baloto, +1.40 on Revancha against 3.12 |
| what the crowd plays | what the crowd does not play (above 31, no dates, no patterns) | moves no hit probability: it is about sharing a prize, the payout side (`baloto pick`), kept apart from this shelf |

The real draws show a run of three consecutive numbers in 41 of 1 082 Baloto
draws (34.2 expected, z +1.18) and 35 of 1 027 Revancha draws (32.5, +0.45).

`seguidas` reads no history. A ticket is drawn from operating-system entropy,
one run taken as it comes; `replay` uses a seeded generator so that it
reproduces. Sources read for the survey: a University of Warsaw working paper
on why players use number strategies (it cites two studies in which betting
on long-undrawn numbers did slightly better than random picks, and a
literature in which no strategy is profitable), Scientific American and
phys.org on unpopular numbers, and press pieces on consecutive numbers.

A ticket is read off a strategy's order the same way every time: the first
balls that no ticket on record for the night carries — that coverage is the
only part that moves a probability — and the five best-placed numbers with a
typical amplitude (24–35), then the next five sharing none.

```
bun experiments/strategies/ticket.ts frias 2
bun experiments/strategies/ticket.ts atrasadas 2
bun experiments/strategies/ticket.ts recientes 2
bun experiments/strategies/ticket.ts seguidas 2
bun experiments/strategies/ticket.ts replay
```

Each strategy is recorded under its own ledger family (`cold/least-drawn`,
`overdue/longest-absent`, `recent/just-drawn`, `runs/three-consecutive`) with
`baloto record`, before the draw. First use, 2026-12-26: 06 11 17 31 38 + 15
and 13 21 23 24 41 + 02; 07 09 32 36 41 + 16 and 11 17 24 38 43 + 08;
02 16 18 19 28 + 12 and 06 20 29 37 40 + 11; 09 18 32 33 34 + 09 and
23 29 40 41 42 + 04.

A new strategy is one more entry in `STRATEGIES` — a score per ball and per
number from the past nights — and goes through `replay` before a ticket of
it is handed to anybody.
