/**
 * Strategies players use, each as a ticket with its record beside it.
 *
 * The owner asked (2026-12-26) for "other strategies that are being used to
 * hit, like the random one or the least likely combinations". The random one
 * is `experiments/random/`. This script holds the ones that read the history:
 *
 *   frias      the least likely by the record: the ball and the numbers that
 *              have come out least over both machines ("cold numbers")
 *   atrasadas  the most overdue: the ball and the numbers absent for the most
 *              nights from both draws ("due numbers")
 *   recientes  the opposite of the overdue: what came out last. Players stay
 *              away from numbers that have just won; this plays them
 *   seguidas   the shape players avoid: a ticket with three or more
 *              consecutive numbers, the rest and the ball at random
 *
 * The first three are an order of the sixteen balls and of the 43 numbers,
 * built from the draws before the night only, and a ticket is read off the
 * order the same way every time: the first ball that no ticket on record for
 * the night carries (rule 2 of CLAUDE.md, the one part that is not a
 * tie-break), and the five best-placed numbers whose amplitude is typical,
 * 24–35 (the owner's preference, `experiments/amplitude`). A second ticket
 * takes the next ball and the next five, sharing no number with the first.
 * `seguidas` reads no history: it draws its shape at random (operating-system
 * entropy for a ticket, a seeded generator in `replay`) and keeps the same
 * coverage rules.
 *
 * None of this is the model and none of it enters `baloto super`. `replay`
 * runs every strategy on the real nights so that the ledger scores a rule
 * with a known record, not a mood.
 *
 *   bun experiments/strategies/ticket.ts <frias|atrasadas|recientes|seguidas> [tickets = 2]
 *   bun experiments/strategies/ticket.ts replay
 */
import { randomInt } from "node:crypto";
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";
import { loadLedger, nextDrawDate, type LedgerTicket } from "../../src/baloto/ledger.ts";
import { MAIN_PICK, MAIN_POOL, SUPER_POOL } from "../../src/baloto/rules.ts";
import { pairNights, type Night } from "../../src/baloto/simulate.ts";

const LOW = 24;
const HIGH = 35;
const WARMUP = 400;

type Rand = () => number;

interface Strategy {
  label: string;
  /** One score per ball, higher first; built from past nights only. */
  balls: (past: Night[], rand: Rand) => number[];
  /** One score per number, read off with a typical amplitude… */
  numbers?: (past: Night[]) => number[];
  /** …or a quintet of a given shape, drawn at random from the numbers not in `taken`. */
  quintet?: (taken: Set<number>, rand: Rand) => number[];
}

/** Operating-system entropy for a ticket; a seeded generator (mulberry32) for the replay. */
const osRand: Rand = () => randomInt(2 ** 32) / 2 ** 32;
const seeded = (seed: number): Rand => {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/** Appearances over both draws of the night, negated: the least drawn scores highest. */
const coldBalls = (past: Night[]): number[] => {
  const s = new Array<number>(SUPER_POOL).fill(0);
  for (const n of past) for (const b of [n.baloto.super, n.revancha.super]) s[b - 1]!--;
  return s;
};
const coldNumbers = (past: Night[]): number[] => {
  const s = new Array<number>(MAIN_POOL).fill(0);
  for (const n of past) for (const x of [...n.baloto.main, ...n.revancha.main]) s[x - 1]!--;
  return s;
};
/** Nights since the last appearance in either draw; never seen counts as the whole history. */
const overdueBalls = (past: Night[]): number[] => {
  const s = new Array<number>(SUPER_POOL).fill(past.length);
  past.forEach((n, t) => {
    for (const b of [n.baloto.super, n.revancha.super]) s[b - 1] = past.length - 1 - t;
  });
  return s;
};
const overdueNumbers = (past: Night[]): number[] => {
  const s = new Array<number>(MAIN_POOL).fill(past.length);
  past.forEach((n, t) => {
    for (const x of [...n.baloto.main, ...n.revancha.main]) s[x - 1] = past.length - 1 - t;
  });
  return s;
};

/** Three or more consecutive numbers somewhere in an ascending quintet. */
export const hasRun = (main: number[]): boolean =>
  main.some((n, i) => i + 2 < main.length && main[i + 1] === n + 1 && main[i + 2] === n + 2);

/** A quintet with a run of three, uniform among those the free numbers allow. */
const runQuintet = (taken: Set<number>, rand: Rand): number[] => {
  const free = Array.from({ length: MAIN_POOL }, (_, i) => i + 1).filter((n) => !taken.has(n));
  for (let attempt = 0; attempt < 1_000_000; attempt++) {
    const pool = [...free];
    const main: number[] = [];
    for (let k = 0; k < MAIN_PICK; k++) main.push(...pool.splice(Math.floor(rand() * pool.length), 1));
    main.sort((a, b) => a - b);
    if (hasRun(main)) return main;
  }
  throw new Error("No quintet with three consecutive numbers among the free ones.");
};

const STRATEGIES: Record<string, Strategy> = {
  frias: { label: "least drawn over both machines", balls: coldBalls, numbers: coldNumbers },
  atrasadas: { label: "absent longest from both draws", balls: overdueBalls, numbers: overdueNumbers },
  recientes: {
    label: "drawn most recently in either draw",
    balls: (past) => overdueBalls(past).map((s) => -s),
    numbers: (past) => overdueNumbers(past).map((s) => -s),
  },
  seguidas: {
    label: "three or more consecutive numbers, the rest and the ball at random",
    balls: (_past, rand) => Array.from({ length: SUPER_POOL }, () => rand()),
    quintet: runQuintet,
  },
};

/** Balls, best score first; ties to the lower ball. */
const ballOrder = (scores: number[]): number[] =>
  scores.map((s, i) => ({ ball: i + 1, s })).sort((a, b) => b.s - a.s || a.ball - b.ball).map((x) => x.ball);

/**
 * The five numbers not in `taken` with the largest total score whose
 * amplitude lies in [LOW, HIGH]; among equal totals, the lower ticket. For
 * each admissible (lowest, highest) pair the best three in between are the
 * three best-scored there, so 43² pairs cover every quintet.
 */
function bestQuintet(scores: number[], taken: Set<number>): number[] {
  const free = Array.from({ length: MAIN_POOL }, (_, i) => i + 1).filter((n) => !taken.has(n));
  let best: number[] | null = null;
  let bestTotal = Number.NEGATIVE_INFINITY;
  for (const lo of free) {
    for (const hi of free) {
      if (hi - lo < LOW || hi - lo > HIGH) continue;
      const middle = free
        .filter((n) => n > lo && n < hi)
        .sort((a, b) => scores[b - 1]! - scores[a - 1]! || a - b)
        .slice(0, MAIN_PICK - 2);
      if (middle.length < MAIN_PICK - 2) continue;
      const ticket = [lo, ...middle, hi].sort((a, b) => a - b);
      const total = ticket.reduce((acc, n) => acc + scores[n - 1]!, 0);
      if (total > bestTotal || (total === bestTotal && best !== null && lexLess(ticket, best))) {
        best = ticket;
        bestTotal = total;
      }
    }
  }
  if (best === null) throw new Error(`No five free numbers with an amplitude of ${LOW}–${HIGH}.`);
  return best;
}

function lexLess(a: number[], b: number[]): boolean {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i]! < b[i]!;
  return false;
}

/** `count` tickets read off a strategy's orders; `takenBalls` are those on record for the night. */
function build(strategy: Strategy, past: Night[], count: number, takenBalls: Set<number>, rand: Rand): LedgerTicket[] {
  const balls = ballOrder(strategy.balls(past, rand)).filter((b) => !takenBalls.has(b));
  if (balls.length < count) throw new Error(`Only ${balls.length} ball(s) left that no ticket on record carries.`);
  const scores = strategy.numbers?.(past);
  const used = new Set<number>();
  const tickets: LedgerTicket[] = [];
  for (let k = 0; k < count; k++) {
    const main = scores ? bestQuintet(scores, used) : strategy.quintet!(used, rand);
    for (const n of main) used.add(n);
    tickets.push({ main, super: balls[k]! });
  }
  return tickets;
}

const two = (n: number): string => String(n).padStart(2, "0");
const pct = (p: number): string => `${(100 * p).toFixed(2)} %`;
const show = (t: LedgerTicket): string => `${t.main.map(two).join(" ")} + ${two(t.super)}`;
const twoDraws = (p: number): number => 1 - (1 - p) ** 2;

const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bancolombia baloto update` first.");
const nights = pairNights([...drawsFor(dataset, "baloto"), ...drawsFor(dataset, "revancha")]);
const latest = nights.at(-1)?.date;
if (!latest) throw new Error("No night with both draws in the dataset.");

const [mode, countArg] = process.argv.slice(2);

if (mode === "replay") {
  const played = nights.length - WARMUP;
  const draws = 2 * played;
  const mean = (MAIN_PICK * MAIN_PICK) / MAIN_POOL;
  const variance = mean * (1 - MAIN_PICK / MAIN_POOL) * ((MAIN_POOL - MAIN_PICK) / (MAIN_POOL - 1));
  const z = (hits: number, p: number, trials: number): number => (hits - trials * p) / Math.sqrt(trials * p * (1 - p));
  const one = twoDraws(1 / SUPER_POOL);
  const both = twoDraws(2 / SUPER_POOL);
  console.log(`${played} nights, ${nights[WARMUP]!.date} to ${latest}; every order built from the draws before the night only.`);
  console.log(`Two tickets with Revancha, nothing else on record. A ball hits on ${pct(one)} of nights, the pair on ${pct(both)};`);
  console.log(`five numbers match ${mean.toFixed(4)} a draw.`);
  for (const [name, strategy] of Object.entries(STRATEGIES)) {
    const ballNights = [0, 0];
    let pair = 0;
    const matches = [0, 0];
    let changed = 0;
    let previous = "";
    for (let t = WARMUP; t < nights.length; t++) {
      const tickets = build(strategy, nights.slice(0, t), 2, new Set(), seeded(t));
      const night = nights[t]!;
      const drawn = [night.baloto.super, night.revancha.super];
      tickets.forEach((ticket, k) => {
        if (drawn.includes(ticket.super)) ballNights[k]!++;
        for (const draw of [night.baloto, night.revancha]) matches[k]! += draw.main.filter((n) => ticket.main.includes(n)).length;
      });
      if (tickets.some((ticket) => drawn.includes(ticket.super))) pair++;
      const key = tickets.map(show).join("|");
      if (t > WARMUP && key !== previous) changed++;
      previous = key;
    }
    const zm = (m: number): string => ((m - draws * mean) / Math.sqrt(draws * variance)).toFixed(2);
    console.log(`\n${name} — ${strategy.label}`);
    console.log(
      `  balls: first ${ballNights[0]} nights (z ${z(ballNights[0]!, one, played).toFixed(2)}), second ${ballNights[1]} ` +
        `(z ${z(ballNights[1]!, one, played).toFixed(2)}), ${(played * one).toFixed(1)} expected each; ` +
        `the pair ${pair} against ${(played * both).toFixed(1)} (z ${z(pair, both, played).toFixed(2)})`,
    );
    console.log(
      `  numbers: first ticket ${(matches[0]! / draws).toFixed(4)} a draw (z ${zm(matches[0]!)}), ` +
        `second ${(matches[1]! / draws).toFixed(4)} (z ${zm(matches[1]!)})`,
    );
    console.log(`  the tickets changed on ${changed} of ${played - 1} consecutive nights`);
  }
  process.exit(0);
}

const strategy = STRATEGIES[mode ?? ""];
const count = Number.parseInt(countArg ?? "2", 10);
if (!strategy || !Number.isInteger(count) || count < 1 || count > 4) {
  console.error(`usage: bun experiments/strategies/ticket.ts <${Object.keys(STRATEGIES).join("|")}> [tickets = 2, at most 4]\n       bun experiments/strategies/ticket.ts replay`);
  process.exit(1);
}
const target = nextDrawDate(latest);
const ledger = await loadLedger();
const onRecord = ledger.entries.filter((e) => e.targetDate === target);
const takenBalls = new Set(onRecord.flatMap((e) => e.tickets).map((t) => t.super));
const tickets = build(strategy, nights, count, takenBalls, osRand);

console.log(`${nights.length} nights with both draws, up to ${latest}. Next draw: ${target}.`);
console.log(onRecord.length === 0 ? "Nothing on record for that night yet." : "On record for that night:");
for (const e of onRecord) console.log(`  ${e.model.padEnd(22)} ${e.tickets.map(show).join("  |  ")}`);
console.log(`\n${mode} — ${strategy.label}`);
if (strategy.numbers) {
  const ballScores = strategy.balls(nights, osRand);
  const numberScores = strategy.numbers(nights);
  console.log(
    `  balls in order (* on record for that night): ${ballOrder(ballScores)
      .map((b) => `${b}${takenBalls.has(b) ? "*" : ""} (${Math.abs(ballScores[b - 1]!)})`)
      .join("  ")}`,
  );
  console.log(
    `  numbers in order, the first fifteen: ${numberScores
      .map((s, i) => ({ n: i + 1, s }))
      .sort((a, b) => b.s - a.s || a.n - b.n)
      .slice(0, 15)
      .map((x) => `${x.n} (${Math.abs(x.s)})`)
      .join("  ")}`,
  );
} else {
  console.log(`  drawn at random, one run taken as it comes; balls on record for that night: ${[...takenBalls].sort((a, b) => a - b).join(" ")}`);
}
console.log("");
for (const t of tickets) console.log(`  ${show(t)}   (amplitude ${t.main[4]! - t.main[0]!})`);
console.log(
  `\nExact on a fair machine, with Revancha: these ${count} alone hit the Súper Balota on ${pct(twoDraws(count / SUPER_POOL))} of nights.`,
);
console.log("The choice is one among equals (`replay`); only the distinct balls are real.");
