# A random ticket, with nothing steered

On 2026-12-26 the owner asked: what if the thing to look for is a random
combination, not one that tries to point at the winners or the most likely?

That is what the study says. Every way of choosing that has been measured
lands on chance, so a ticket drawn at random is exactly as likely as any
other: 1 in 962 598 for the five numbers, 1 in 16 for the Súper Balota. In
`baloto algorithms` the random ticket is the baseline (0.5921 matches a
ticket against 0.5814 by chance, z +0.43, on 1 082 draws) and stands third of
eight; in the blind challenge a random order stayed within ±1.7.

`ticket.ts` draws from operating-system entropy and keeps only coverage,
which is arithmetic and not a choice of numbers:

- the Súper Balotas come without replacement, and never one that a ticket
  already on record for the night carries (`--balls "n n …"`). Two balls drawn
  independently coincide one time in sixteen, and then two tickets with
  Revancha are worth 12.11 % instead of 23.44 %;
- the tickets of one run share no number (one shuffle of the 43, cut in
  fives).

```
bun experiments/random/ticket.ts 2 --balls "3 1 10 6 14 7"
```

One run, taken as it comes; it is not reproducible. The tickets go to the
ledger under `random/os-entropy` with `baloto record`, before the draw, so
that this family is scored like the others. First use: 03 18 20 37 43 + 05
and 04 09 22 27 38 + 13 for 2026-12-26.

The owner already had a tool of the same kind: the numbered list of 1 000
simulated draws (`experiments/balotera/`), from which he names a line.
