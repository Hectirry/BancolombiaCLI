# gnh1201/lotto_genetic_algorithm on the Baloto history

Archived evidence for the registry row "Genetic algorithm fitting a seeded
generator to past draws" in `CLAUDE.md`. Not part of the CLI, not a tournament
entry; nothing here changes a recommendation.

[`gnh1201/lotto_genetic_algorithm`](https://github.com/gnh1201/lotto_genetic_algorithm)
(commit `e64d9b2`, 2025-07-28) plays the Korean Lotto 6/45. Its README lists
its "latest wins": two, one and one ticket(s) with three matches, the
5 000-won minimum prize. The idea: a Mersenne Twister seeded with
`int(x*a + n*b + c*d + e)` (x the draw number, n the position in the ticket,
d the number generated just before) is asked to reproduce the last 100 draws,
and a genetic algorithm (`geneticalgorithm2`) searches the four integers
a, b, c, e in 0..10 000 that score best (3, 4, 5, 6 matches = 25, 50, 75, 100
points). The winning generator is then run on the next draw number. A second
script, `test_showns.py`, plays numbers absent from recent draws mixed with
random ones.

## What `wf.py` keeps and what it adapts

Kept unchanged: the generator (`make_num` is read from the clone and checked
value for value against the vectorised version used for the run), the chained
construction with its duplicate redraws, the scoring, the 100-draw window,
`geneticalgorithm2` 6.2.12 with the repository's own parameters (255
iterations, defaults otherwise), and the ten tickets it prints: the best
individual and nine distinct individuals of the last generation.

Adapted, because Baloto is not Lotto 6/45: five mains from 1..43 and a Súper
Balota from 1..16 generated sixth (chained on the fifth main, not deduplicated
against the mains); a match is a main in common plus one for the Súper
Balota; x is the position of the draw since 2018 (any counter that grows by
one per draw plays the same part). Two defects of the original are corrected
and documented in the docstring: `make_num(…, 1, 45)` can never return 45,
and with b = 0 the duplicate redraw loops for ever (`geneticalgorithm2` calls
the function without its timeout, so the original hangs; here the redraw stops
at 1 000 attempts and the vector scores 0; none of the tickets handed out
was affected).

`python -I wf.py <clone> check` verifies the transcription:

- `make_num`: 3 000 of 3 000 values identical to the clone's;
- the clone's own fitness function `f` (Lotto 6/45, unchanged) against the
  vectorised chain: 40 of 40 parameter vectors scored identically;
- the Baloto adaptation against a direct transcription: 40 of 40.

`test_showns.py` is replayed in `analyse.py`: the numbers absent from the ten
draws before the latest (it reads `rows[1:11]`, skipping the newest) joined
with six random numbers, five drawn from that pool; the Súper Balota by the
same rule on its own 16 with two random balls joined.

## Results

Walk-forward on each machine separately: every draw from the 401st on
(607 draws, 2021-12-08 to 2026-12-19) predicted by a genetic algorithm fitted
to the 100 draws before it only. 1 214 fits, 1 287 s on 4 cores. Chance for one
ticket in one draw: 25/43 = 0.5814 main matches, 1/16 for the Súper Balota,
0.341 of the repository's points, 1.30 % for three or more matches (Súper
counted), so 37.9 Súper hits and 7.9 three-match draws expected.

| | Baloto | z | Revancha | z |
| --- | --- | --- | --- | --- |
| In sample (the 100 draws it was fitted to): points per draw | 2.034 | | 2.032 | |
| In sample: main matches per draw | 0.7036 | | 0.7038 | |
| In sample: Súper Balota rate | 8.73 % | | 8.73 % | |
| **Next draw**: Súper Balota hits (best ticket) | 39 / 607 | +0.18 | 46 / 607 | +1.35 |
| Next draw: main matches per draw | 0.5865 | +0.18 | 0.6129 | +1.14 |
| Next draw: points per draw | 0.371 | +0.24 | 0.329 | −0.09 |
| Next draw: three or more matches | 9 (p 0.78) | | 8 (p 1.00) | |
| Ten printed tickets: nights with a Súper hit | 279 vs 282.9 | | 281 vs 285.3 | |
| `test_showns` rule: Súper Balota hits | 36 / 607 | −0.32 | 48 / 607 | +1.69 |
| `test_showns` rule: main matches per draw | 0.5766 | −0.17 | 0.5387 | −1.54 |

In sample the algorithm "learns": six times chance in points, 0.70 matches
against 0.58. **The control says what that is.** `fair.py` writes a history of
the same length drawn uniformly at random; fitted on 80 of its nights, the
algorithm reaches 2.066 points, 0.7022 matches and 9.16 % Súper Balotas —
the same as on the real draws over the same 80 nights (2.031, 0.7056,
8.60 %). It fits noise as well as it fits Baloto: the in-sample score
is the best of about 25 000 vectors tried out of 10¹⁶, a selection effect.
Out of sample, on the next draw, everything returns to chance on both
machines; nothing nears the Bonferroni threshold of about 3.1. The largest
figures (+1.35 and +1.69 for the Súper Balota) are both on Revancha and do
not replicate on Baloto (+0.18, −0.32), and the second comes with −1.54 on
the mains of the same tickets.

The ten printed tickets carry 7.5 distinct Súper Balotas a night on average,
because the last generation repeats balls; they hit as often as those distinct
balls allow (N/16, rule 2 of `CLAUDE.md`), no more.

Why it could not have worked: the method assumes the draws come out of a
seeded pseudo-random generator whose seed formula can be recovered. Baloto and
Revancha are drawn by air machines (`experiments/balotera/`); there is no seed.
Even for a real Mersenne Twister, four integers in 0..10 000 searched by a
genetic algorithm would not recover a state of 19 937 bits. The best vector
changed on every one of the 606 consecutive nights on both machines — no
generator was found, only a different fit to a different window each night.

## Files

- `export.ts` — writes the cleaned draws of both machines to JSON
  (`bun experiments/genetic/export.ts draws.json`; add `--since 2018-01-03`
  for the history this experiment was run on — the dataset has started on
  2017-04-22 since 2026-12-25).
- `wf.py` — the adaptation, the checks against the clone, the walk-forward run.
- `analyse.py` — scores the run and replays `test_showns.py`.
- `fair.py` — the fair control history.
- `results.json` — the summary printed above, with the fair control.
- `nights.json.gz` — every fit: parameters, in-sample score, the ten tickets
  and the draw that followed (`gunzip` it and pass it to `analyse.py`).

## Reproduce

A Python 3.13 venv with `geneticalgorithm2==6.2.12 OppOpPopInit==1.2.0 numpy
pandas` (`OppOpPopInit` 2.x breaks `geneticalgorithm2` 6.2.12), a clone of the
repository at `e64d9b2`, then:

```
bun experiments/genetic/export.ts draws.json
python -I wf.py <clone> check
python -I wf.py <clone> draws.json out.json 4 400     # about 21 min on 4 cores
python -I analyse.py draws.json out.json summary.json
python -I fair.py draws.json fair.json 1
python -I wf.py <clone> fair.json fair-out.json 4 400 80
```

`wf.py` writes a 108 MB seed table next to its output (`out.json.table.npy`);
delete it afterwards.
