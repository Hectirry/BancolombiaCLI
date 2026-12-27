/**
 * Tickets drawn at random, with nothing steered.
 *
 * The owner asked (2026-12-26): what if the thing to look for is a random
 * combination, not one that tries to point at the winners or the most likely?
 * That is what every measurement in this repository says: on a machine nobody
 * has told apart from a fair one, a random ticket is exactly as likely as any
 * other, and in `baloto algorithms` the random ticket is the honest baseline
 * that no predictor beats.
 *
 * So this draws from operating-system entropy and keeps only what is not a
 * choice of numbers but arithmetic — coverage (rules 2 and 5 of CLAUDE.md):
 *
 *   - the Súper Balotas are drawn without replacement, and never one that a
 *     ticket already on record for the night carries (`--balls`): two tickets
 *     with the same ball cover one sixteenth, not two;
 *   - the tickets of one run share no main number (one shuffle of the 43,
 *     cut in fives). The numbers of other tickets are not avoided: that would
 *     leave a handful to draw from, for a gain in the second decimal.
 *
 * One run, taken as it comes. It is not reproducible and is not meant to be.
 *
 *   bun experiments/random/ticket.ts [tickets = 2] [--balls "n n …"]
 */
import { randomInt } from "node:crypto";

const args = process.argv.slice(2);
const ballsAt = args.indexOf("--balls");
const taken = new Set(
  ballsAt >= 0
    ? (args[ballsAt + 1] ?? "")
        .split(/[\s,]+/)
        .filter(Boolean)
        .map((n) => Number.parseInt(n, 10))
    : [],
);
const tickets = Number.parseInt((ballsAt === 0 ? undefined : args[0]) ?? "2", 10);
const freeBalls = Array.from({ length: 16 }, (_, i) => i + 1).filter((b) => !taken.has(b));
if (
  !Number.isInteger(tickets) ||
  tickets < 1 ||
  tickets > 8 ||
  tickets > freeBalls.length ||
  [...taken].some((b) => !Number.isInteger(b) || b < 1 || b > 16)
) {
  console.error('usage: bun experiments/random/ticket.ts [tickets = 2, at most 8] [--balls "n n …"]');
  process.exit(1);
}

/** Fisher–Yates with the operating system's generator: every order equally likely. */
const shuffle = (items: number[]): number[] => {
  const a = [...items];
  for (let i = a.length - 1; i > 0; i--) {
    const j = randomInt(i + 1);
    [a[i], a[j]] = [a[j]!, a[i]!];
  }
  return a;
};

const numbers = shuffle(Array.from({ length: 43 }, (_, i) => i + 1));
const balls = shuffle(freeBalls);
const pad = (n: number): string => String(n).padStart(2, "0");
for (let t = 0; t < tickets; t++) {
  const main = numbers.slice(5 * t, 5 * t + 5).sort((x, y) => x - y);
  console.log(`${main.map(pad).join(" ")} + ${pad(balls[t]!)}`);
}
