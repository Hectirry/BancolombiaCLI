# Tickets by three agents, each with its own criterion

On 2026-12-24 the owner asked for agents to hand him a combination each "by
their own criteria". Three were deployed, each with a different angle and free
to define its rule inside it; each fixed the rule before replaying it. Their
tickets are a ledger family of their own (`agents/own-criteria`), never
`super/*`, and nothing here changes a recommendation.

The part that is real is coverage, as for the judgment ticket
(`experiments/judgment/`): every agent excludes the balls and numbers of the
tickets already on record for the night and of the agents before it, so the
tickets add up (rules 2 and 5 of `CLAUDE.md`). The rules themselves are an
order among equals, and the replay says so.

| Script | Rule | Replay, 609 nights, both draws: ball | mains per draw (0.5814) |
| --- | --- | --- | --- |
| `form.py` — recent form | appearances over both machines, exponential average with a half-life of 8 nights minus one of 40; highest first, first five with amplitude 24–35 | 62 hits against 76.1, z −1.67 | 0.5920, z +0.54 |
| `gaps.py` — gaps and returns | how often, in its own history, an absence as long as the current one ended right there (shrunk toward the fair rate with 20 pseudo-absences), Baloto + Revancha; best five with amplitude 24–35 | 83 against 76.1, z +0.81 | 0.5731, z −0.43 |
| `structure.js` — structure of a draw | a typical layout (2–3 odd, 2–3 up to 21, no consecutive pair, sum 92–128, amplitude 24–35) and, inside it, the five whose ten pairs came out together most often; the ball under which those five matched best | 67 against 76.1, z −1.08 | 0.5632, z −0.93 |

Each replay is the first and only run of its rule (nights 401–1009, pick
rebuilt from earlier draws only, no exclusions). Machine by machine the signs
flip: `form.py` mains −1.73 on Baloto and +2.49 on Revancha, `gaps.py` ball
−1.18 and +2.33. Two of the three partly re-read plain frequency: frequent
numbers have more short absences and more pairs.

## First use: 2026-12-26

On record before the agents: 04 05 08 25 32 + 10, 03 12 14 19 31 + 03,
06 09 13 17 39 + 01.

- `form.py` → **02 16 23 29 37 + 06**
- `gaps.py` → **15 22 27 33 42 + 14**
- `structure.js` → first 07 16 18 26 37 + 11, which shared 16 and 37 with the
  first agent; rebuilt with the earlier agents excluded → **01 18 21 34 36 + 07**

Six tickets on the night, six balls and thirty numbers, none shared: with
Revancha, 60.94 % for the Súper Balota and 64.37 % to win anything ($54.000);
the three agent tickets alone 33.98 % and 36.92 % ($27.000).

## Reproduce

```
bun experiments/genetic/export.ts draws.json
python3 -I form.py draws.json --mains 3,4,5,6,8,9,12,13,14,17,19,25,31,32,39 --balls 10,3,1
python3 -I gaps.py draws.json --mains <the above plus the first ticket> --balls 10,3,1,6
bun structure.js draws.json pick "<the above plus the second ticket>" "10 3 1 6 14"
bun structure.js draws.json replay
```

`form.py` and `gaps.py` print their replay after the ticket.
