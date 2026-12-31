# An agent that has not learned tries to win

Archived run of 2026-12-30. Not part of the CLI; nothing here changes `super`.

The owner asked for "an analysis with everything learned, and an agent that
has not learned to try to win Baloto". The analysis is
`docs/ANALISIS-2026-12-30.md`. This directory is the agent.

## How it was kept blind

Agents started from this repository normally carry `CLAUDE.md`, and with it
the whole study, in their context. Three one-line probes before the launch:
the general-purpose and the catch-all agent types answered that they had it,
the `Explore` type that it did not. So the agent was an `Explore` agent, on
the session's own model, told to open nothing in the repository or in
`~/.bancolombia` and not to search the web. It received one file — the history
of draws as a CSV (`export.ts`: 2 113 draws to 2026-12-28) — the rules of the
game, and the mission: choose two tickets with Revancha for 2027-01-02 so as
to give the player the best chance of winning, by whatever method it judged
best. Nothing about coverage, tournaments or what had been tried.

The first copy of the CSV was written from the raw file and carried the two
archive artefacts of 2022-11-10 (a copy of the draws of the day before). The
agent was told mid-run, the file was rewritten through `drawsFor`, and it
reran the two figures that had used those rows.

## What it did (`REPORT.md` is its own report, unedited)

About 130 tests in eleven minutes, and the registry's verdict reached alone:
"the history contains no usable signal, so the tickets are built for
coverage, not prediction". Two distinct balls, ten distinct numbers. It met
the same flukes the study keeps as watch items — counts that are too even,
Baloto's shortage of repeats at lag 2 (z −2.63), Baloto against the previous
night's Revancha (z −2.32) — and set them aside for the same reason.

Its script (`script.py`, byte for byte what it handed in: SHA-256
`db9dc3de…c458`, checked) uses the history only if a chi-square gate at a
family-wise 0.1 % opens, which it never has. Otherwise it draws the pair by a
hash of the history, among numbers above 31. That last part is a crowd
criterion — fewer co-winners, the payout side — which the owner has ruled out
for `super` (rule 1). It is the agent's own choice and stays in this family.

Checked here, not taken from the report: main-number χ² 27.3 (most drawn 4,
269 times; least 38, 206), Súper Balota χ² 13.8 (13, 148 times; 6, 110), and
the two z above.

## Replay (`replay.py`)

The script, given only the draws before each night, two tickets with
Revancha, 629 nights from 2021-10-06 to 2026-12-28:

| Measure | Result | Chance | z |
| --- | --- | --- | --- |
| Nights with the Súper Balota | 149 | 147.4 | +0.15 |
| Numbers, first ticket, a draw | 0.5866 | 0.5814 | +0.27 |
| Numbers, second ticket, a draw | 0.6073 | 0.5814 | +1.35 |
| Nights with any prize | 158 (25.12 %) | 25.72 % | |

It never repeated a ball or a number between its two tickets. Three random
pickers run through the same harness gave −0.44, +2.48 and −0.34 on the ball:
that is how much luck 629 nights can show.

Tickets for 2027-01-02, as handed in: 33 35 36 39 42 + 13 and
32 37 38 40 43 + 14. Family `naive/fresh-agent`.

    bun experiments/naive/export.ts <sorteos.csv>
    python3 -I experiments/naive/script.py <sorteos.csv>
    python3 -I experiments/naive/replay.py python3 experiments/naive/script.py <sorteos.csv>
