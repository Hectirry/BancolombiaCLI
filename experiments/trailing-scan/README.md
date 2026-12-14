# Trailing scan: is a Súper Balota running hot right now?

Archived evidence for the watch item on ball 10 in the research registry
(`CLAUDE.md`, row "Extreme-value / scan statistics"). Not a tournament entry;
it changes no recommendation.

`bun experiments/trailing-scan/scan.ts` takes the hottest ball over 16 balls,
8 trailing windows (the last 20 to 300 draws) and both machines, and asks how
often a fair pair of machines, searched the same way, shows a run at least
that hot.

## 2026-12-13, 1 004 draws per machine

- Baloto: ball 10 came out 25 times in the last 200 draws, 12.5 expected
  (z = 3.65; that one cell alone has probability 0.08 %). By blocks of 50, the
  last six: 2, 3, 8, 5, 5, 7 against 3.1 expected.
- Revancha, same ball, same 200 draws: 8 times. The twin machine does not
  show it. Its own hottest run is ball 8, 11 times in the last 75 (z = 3.01).
- A fair pair of machines shows a trailing run at least as hot as Baloto's in
  **14.1 %** of histories. One in seven: not evidence.
- The change-point model (`online.ts`, hazard 1/200) gives ball 10 a one-step
  probability of 8.48 % in Baloto and 6.51 % in Revancha, against 6.25 %; it
  puts 18.3 % on a change of regime within Baloto's last 50 draws, less than
  the 22.2 % its prior gives with no evidence at all.

## What would settle it

If ball 10 really came out at 12.5 % in Baloto, telling that from 6.25 % with
80 % power at the 5 % level takes about 145 further Baloto draws — eleven
months. Until then this is the hottest of many cells searched. Recount with
the script after the draws accumulate; the prediction of a fair machine is
that the run dissolves: about 9 appearances in the next 145 draws, not 18.

On the owner's request for one combination by judgment alone (2026-12-13),
this run was the tie-break for the Súper Balota: ledger entry
`judgment/own-criteria` for 2026-12-14, 04 05 08 25 32 + 10. The routine
ticket for that night already carried ball 10, so when the owner asked for a
new one the same evening it was replaced, before the draw, by
14 27 33 36 42 + 13 (`experiments/judgment/ticket.ts`: a ball and numbers no
ticket on record carries, then the same order).
