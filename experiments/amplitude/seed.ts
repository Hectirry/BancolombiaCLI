/**
 * The seed for tickets that look like an ordinary draw.
 *
 * The owner finds tickets with an odd spread senseless (2026-11-16). The
 * amplitude of a draw (max − min) has its middle half between 24 and 35, and
 * tickets of every amplitude are exactly as likely as each other, so asking
 * for a typical one costs nothing (see README.md in this folder). The main
 * numbers stay chosen by structure only — disjoint tickets from
 * `optimiseCoverage` — and the amplitude only decides which seed is used:
 * the first one, counting up from the date seed (MMDD), whose tickets all
 * fall in the range.
 *
 *   bun experiments/amplitude/seed.ts <start seed> [tickets = 2] [low = 24] [high = 35] [--avoid "n n n …"]
 *
 * `--avoid` (2026-12-26) lists the main numbers of the other tickets on
 * record for the night — the judgment and agent tickets. Tickets that share
 * no number cannot both reach three matches on different numbers, so sharing
 * none across the whole night is rule 5 of CLAUDE.md read across ledger
 * entries. With it the script prints the plain next typical seed for
 * reference and stops at the first one that also shares no number with them.
 */
import { optimiseCoverage } from "../../src/baloto/coverage.ts";

const args = process.argv.slice(2);
const avoidAt = args.indexOf("--avoid");
const avoid = new Set(
  avoidAt >= 0
    ? (args[avoidAt + 1] ?? "")
        .split(/[\s,]+/)
        .filter(Boolean)
        .map((n) => Number.parseInt(n, 10))
    : [],
);
const [startArg, ticketsArg, lowArg, highArg] = avoidAt >= 0 ? args.slice(0, avoidAt) : args;
const start = Number.parseInt(startArg ?? "", 10);
if (!Number.isInteger(start) || [...avoid].some((n) => !Number.isInteger(n) || n < 1 || n > 43)) {
  console.error(
    'usage: bun experiments/amplitude/seed.ts <start seed> [tickets = 2] [low = 24] [high = 35] [--avoid "n n n …"]',
  );
  process.exit(1);
}
const tickets = Number.parseInt(ticketsArg ?? "2", 10);
const low = Number.parseInt(lowArg ?? "24", 10);
const high = Number.parseInt(highArg ?? "35", 10);
const amplitude = (main: number[]): number => Math.max(...main) - Math.min(...main);
const show = (seed: number, mains: number[][]): string =>
  `${seed}  ${mains.map((m) => m.map((n) => String(n).padStart(2, "0")).join(" ")).join(" | ")}  ` +
  `amplitudes ${mains.map(amplitude).join(", ")}`;

// Without numbers to avoid a typical seed turns up within a few dozen. With
// twenty of the 43 taken, two tickets are clear of them at a rate of the
// order of C(23,10)/C(43,10), one seed in 1 700.
const span = avoid.size > 0 ? 400_000 : 500;
let typicalSeen = 0;
for (let seed = start; seed < start + span; seed++) {
  const mains = optimiseCoverage(tickets, seed).tickets.map((t) => t.main);
  const typical = mains.every((m) => amplitude(m) >= low && amplitude(m) <= high);
  if (avoid.size === 0) {
    console.log(`${show(seed, mains)}${typical ? `  <- all within ${low}–${high}` : ""}`);
    if (typical) process.exit(0);
    continue;
  }
  if (!typical) continue;
  const shared = mains.flat().filter((n) => avoid.has(n));
  if (typicalSeen++ === 0) {
    console.log(`${show(seed, mains)}  <- next typical seed, shares ${shared.length} with the night's other tickets`);
  }
  if (shared.length === 0) {
    console.log(`${show(seed, mains)}  <- all within ${low}–${high}, shares none (typical seed no. ${typicalSeen})`);
    process.exit(0);
  }
}
console.error(
  `no seed in ${start}…${start + span - 1} gives ${tickets} tickets all within ${low}–${high}` +
    (avoid.size > 0 ? " and clear of the numbers to avoid" : ""),
);
process.exit(1);
