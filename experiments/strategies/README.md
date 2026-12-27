# Strategies players use, each with its record

On 2026-12-26 the owner asked for "other strategies that are being used to
hit, like the random one or the least likely combinations". The random one is
`experiments/random/`. `ticket.ts` holds the ones that read the history:

| Strategy | What it plays | Balls, pair of two (147.0 nights expected) | Numbers, matches a draw (0.5814) |
| --- | --- | --- | --- |
| `frias` | the least drawn over both machines ("cold") | 136 (z −1.03) | 0.5909 (+0.49), 0.6116 (+1.57) |
| `atrasadas` | absent for the most nights from both draws ("due") | 153 (z +0.57) | 0.5702 (−0.58), 0.6061 (+1.28) |

Walk-forward on 627 nights (2021-10-06 to 2026-12-23), two tickets with
Revancha, every order built from the draws before the night only. Both are
inside noise, like every other way of choosing that has been measured
(CLAUDE.md, research registry). The cold tickets changed on 223 of 626
consecutive nights, the overdue ones on 599.

A ticket is read off a strategy's order the same way every time: the first
balls that no ticket on record for the night carries — that coverage is the
only part that moves a probability — and the five best-placed numbers with a
typical amplitude (24–35), then the next five sharing none.

```
bun experiments/strategies/ticket.ts frias 2
bun experiments/strategies/ticket.ts atrasadas 2
bun experiments/strategies/ticket.ts replay
```

Each strategy is recorded under its own ledger family (`cold/least-drawn`,
`overdue/longest-absent`) with `baloto record`, before the draw. First use,
2026-12-26: 06 11 17 31 38 + 15 and 13 21 23 24 41 + 02; 07 09 32 36 41 + 16
and 11 17 24 38 43 + 08.

A new strategy is one more entry in `STRATEGIES` — a score per ball and per
number from the past nights — and goes through `replay` before a ticket of
it is handed to anybody.
