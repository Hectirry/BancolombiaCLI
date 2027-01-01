/**
 * A ticket by judgment, for the nights the owner asks for one "by your own
 * rules and criteria" (2026-12-13, twice the same evening).
 *
 * It is not the model. `baloto super` stays as it is and nothing here enters
 * a recommendation. It exists so that the judgment is the same three steps
 * every time it is asked for, and is scored in the ledger under its own
 * family (`judgment/own-criteria`) instead of being improvised and remembered.
 *
 * 1. COVERAGE FIRST — the one step that is not a tie-break. The ticket takes
 *    a Súper Balota and five numbers that no ticket already on record for
 *    that night carries. Tickets on k distinct balls hit at k/16 whatever the
 *    machine does, and tickets that share no number can never reach three
 *    matches on the same draw, so their chances add (CLAUDE.md, rules 2 and
 *    5). The first judgment ticket for 2026-12-14 carried ball 10, which the
 *    routine ticket for that night already carried: two tickets, one ball.
 * 2. THE BALL — of those left, the highest one-step probability under the
 *    change-point model (`online.ts`, hazard 1/200 as fixed there) summed
 *    over Baloto and Revancha, because the ticket plays both draws.
 * 3. THE NUMBERS — of those left, the five most drawn over both machines
 *    whose amplitude (max − min) is typical, 24–35: the owner's preference,
 *    which changes no probability (`experiments/amplitude`). Ties go to the
 *    lower numbers.
 *
 * Steps 2 and 3 are an order among equals, and `replay` says so with the real
 * nights: each night the order is rebuilt from the draws before it only.
 *
 *   bun experiments/judgment/ticket.ts           the ticket for the next draw
 *   bun experiments/judgment/ticket.ts replay    steps 2 and 3 on the real nights
 */
import { mainHitExact, winAnythingExact } from "../../src/baloto/coverage.ts";
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";
import { loadLedger, nextDrawDate, type LedgerTicket } from "../../src/baloto/ledger.ts";
import { changePoint } from "../../src/baloto/online.ts";
import { MAIN_PICK, MAIN_POOL, SUPER_POOL } from "../../src/baloto/rules.ts";
import { pairNights, type Night } from "../../src/baloto/simulate.ts";

const LOW = 24;
const HIGH = 35;
const WARMUP = 400;

const two = (n: number): string => String(n).padStart(2, "0");
const pct = (p: number): string => `${(100 * p).toFixed(2)} %`;
const show = (t: LedgerTicket): string => `${t.main.map(two).join(" ")} + ${two(t.super)}`;

/** Balls, most probable first under the change-point model summed over both machines. */
function ballOrder(nights: Night[]): { ball: number; p: number }[] {
  const baloto = changePoint(nights.map((n) => n.baloto.super)).probs;
  const revancha = changePoint(nights.map((n) => n.revancha.super)).probs;
  return baloto
    .map((p, i) => ({ ball: i + 1, p: p + revancha[i]! }))
    .sort((a, b) => b.p - a.p || a.ball - b.ball);
}

/** Appearances of each main number over both draws of the given nights. */
function mainCounts(nights: Night[]): number[] {
  const counts = new Array<number>(MAIN_POOL).fill(0);
  for (const night of nights) for (const n of [...night.baloto.main, ...night.revancha.main]) counts[n - 1]!++;
  return counts;
}

/**
 * The five numbers not in `taken` with the largest total count whose
 * amplitude lies in [low, high]; among equal totals, the lower ticket.
 * For each admissible (lowest, highest) pair the best three in between are
 * the three most drawn there, so 43² pairs cover all 962 598 quintets.
 */
function bestQuintet(counts: number[], taken: Set<number>, low = LOW, high = HIGH): number[] {
  const free = Array.from({ length: MAIN_POOL }, (_, i) => i + 1).filter((n) => !taken.has(n));
  let best: number[] | null = null;
  let bestTotal = -1;
  for (const lo of free) {
    for (const hi of free) {
      if (hi - lo < low || hi - lo > high) continue;
      const middle = free
        .filter((n) => n > lo && n < hi)
        .sort((a, b) => counts[b - 1]! - counts[a - 1]! || a - b)
        .slice(0, MAIN_PICK - 2);
      if (middle.length < MAIN_PICK - 2) continue;
      const ticket = [lo, ...middle, hi].sort((a, b) => a - b);
      const total = ticket.reduce((acc, n) => acc + counts[n - 1]!, 0);
      if (total > bestTotal || (total === bestTotal && best !== null && lexLess(ticket, best))) {
        best = ticket;
        bestTotal = total;
      }
    }
  }
  if (best === null) throw new Error(`No five free numbers with an amplitude of ${low}–${high}.`);
  return best;
}

function lexLess(a: number[], b: number[]): boolean {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i]! < b[i]!;
  return false;
}

/** From the probability in one draw to the probability in at least one of the night's two. */
const twoDraws = (p: number): number => 1 - (1 - p) ** 2;

const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bancolombia baloto update` first.");
// `drawsFor` is the history every other tool reads: valid draws, archive artefacts removed.
const nights = pairNights([...drawsFor(dataset, "baloto"), ...drawsFor(dataset, "revancha")]);
const latest = nights.at(-1)?.date;
if (!latest) throw new Error("No night with both draws in the dataset.");

if (process.argv[2] === "replay") {
  const played = nights.length - WARMUP;
  const first = { nights: 0, baloto: 0, revancha: 0 };
  const second = { nights: 0, baloto: 0, revancha: 0 };
  let pair = 0;
  const quintets = [
    { matches: 0, threePlus: 0 },
    { matches: 0, threePlus: 0 },
  ];
  for (let t = WARMUP; t < nights.length; t++) {
    const past = nights.slice(0, t);
    const night = nights[t]!;
    const order = ballOrder(past).map((x) => x.ball);
    const drawn = [night.baloto.super, night.revancha.super];
    [first, second].forEach((tally, k) => {
      if (drawn.includes(order[k]!)) tally.nights++;
      if (drawn[0] === order[k]) tally.baloto++;
      if (drawn[1] === order[k]) tally.revancha++;
    });
    if (drawn.includes(order[0]!) || drawn.includes(order[1]!)) pair++;
    const counts = mainCounts(past);
    const top = bestQuintet(counts, new Set());
    const next = bestQuintet(counts, new Set(top));
    [top, next].forEach((ticket, k) => {
      for (const draw of [night.baloto, night.revancha]) {
        const m = draw.main.filter((n) => ticket.includes(n)).length;
        quintets[k]!.matches += m;
        if (m >= 3) quintets[k]!.threePlus++;
      }
    });
  }
  const z = (hits: number, p: number, trials: number): number => (hits - trials * p) / Math.sqrt(trials * p * (1 - p));
  const one = twoDraws(1 / SUPER_POOL);
  const both = twoDraws(2 / SUPER_POOL);
  console.log(`${played} nights, ${nights[WARMUP]!.date} to ${latest}; every order built from the draws before the night only.`);
  console.log(`A ball that plays Baloto and Revancha hits on ${pct(one)} of nights: ${(played * one).toFixed(1)} expected.`);
  [first, second].forEach((tally, k) =>
    console.log(
      `  ${k === 0 ? "first " : "second"} ball of the order: ${tally.nights} nights (z ${z(tally.nights, one, played).toFixed(2)}); ` +
        `Baloto ${tally.baloto}, Revancha ${tally.revancha}, ${(played / SUPER_POOL).toFixed(1)} expected in each`,
    ),
  );
  console.log(`  the two together: ${pair} nights against ${(played * both).toFixed(1)} (z ${z(pair, both, played).toFixed(2)})`);
  const draws = 2 * played;
  const mean = (MAIN_PICK * MAIN_PICK) / MAIN_POOL;
  const variance = mean * (1 - MAIN_PICK / MAIN_POOL) * ((MAIN_POOL - MAIN_PICK) / (MAIN_POOL - 1));
  const threePlus = mainHitExact([[1, 2, 3, 4, 5]]);
  quintets.forEach((q, k) =>
    console.log(
      `  ${k === 0 ? "most drawn five (typical amplitude)" : "the next five, sharing none        "}: ` +
        `${(q.matches / draws).toFixed(4)} matches a draw against ${mean.toFixed(4)} ` +
        `(z ${((q.matches - draws * mean) / Math.sqrt(draws * variance)).toFixed(2)}); ` +
        `three or more in ${q.threePlus} of ${draws} draws, ${(draws * threePlus).toFixed(1)} expected`,
    ),
  );
  process.exit(0);
}

const target = nextDrawDate(latest);
const ledger = await loadLedger();
const onRecord = ledger.entries.filter((e) => e.targetDate === target);
const held = onRecord.flatMap((e) => e.tickets);
const takenBalls = new Set(held.map((t) => t.super));
const takenNumbers = new Set(held.flatMap((t) => t.main));

const order = ballOrder(nights);
const ball = (order.find((x) => !takenBalls.has(x.ball)) ?? order[0]!).ball;
const counts = mainCounts(nights);
const main = bestQuintet(counts, takenNumbers);
const ticket: LedgerTicket = { main, super: ball };

console.log(`${nights.length} nights with both draws, up to ${latest}. Next draw: ${target}.`);
console.log(onRecord.length === 0 ? "Nothing on record for that night yet." : "On record for that night:");
for (const e of onRecord) console.log(`  ${e.model.padEnd(22)} ${e.tickets.map(show).join("  |  ")}`);
console.log(`\nBalls by the change-point model, Baloto + Revancha (${pct(2 / SUPER_POOL)} each if all sixteen are equal):`);
console.log(`  ${order.map((x) => `${x.ball}${takenBalls.has(x.ball) ? "*" : ""} ${(100 * x.p).toFixed(2)}`).join("   ")}`);
const expected = (nights.length * 2 * MAIN_PICK) / MAIN_POOL;
const ranked = counts.map((c, i) => ({ n: i + 1, c })).sort((a, b) => b.c - a.c || a.n - b.n);
console.log(`Numbers by appearances over both machines (${expected.toFixed(1)} expected), the first fifteen:`);
console.log(`  ${ranked.slice(0, 15).map((x) => `${x.n}${takenNumbers.has(x.n) ? "*" : ""} ${x.c}`).join("   ")}`);
console.log("  (* already carried by a ticket on record for that night)");

console.log(`\nTicket by judgment: ${show(ticket)}   (amplitude ${main[4]! - main[0]!})`);
const night = (tickets: LedgerTicket[]): string => {
  const balls = new Set(tickets.map((t) => t.super)).size;
  return `Súper Balota ${pct(twoDraws(balls / SUPER_POOL))}, win anything ${pct(twoDraws(winAnythingExact(tickets)))}`;
};
console.log("Exact on a fair machine, every ticket with Revancha:");
console.log(`  this ticket alone:                    ${night([ticket])}`);
if (held.length > 0) {
  console.log(`  the ${held.length} on record without it:          ${night(held)}`);
  console.log(`  the ${held.length} on record plus this one:       ${night([...held, ticket])}`);
  for (const other of held) console.log(`  this one with ${show(other)}:   ${night([other, ticket])}`);
}
console.log("\nThe ball and the numbers are an order among equals (`replay`); the coverage lines are exact.");
