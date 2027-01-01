/**
 * Wald's question, asked of Baloto: where are the holes missing?
 *
 * Abraham Wald, 1943: the bombers that came back showed where a plane can be
 * hit and still fly; the armour belonged where the returning planes had no
 * holes. Read on a lottery that is two questions.
 *
 *  1. The board. Every draw leaves ten pairs, ten triples and five quadruples
 *     of numbers "hit". Does the history leave more combinations untouched
 *     than a fair machine would (a blind zone), or fewer (a machine that
 *     evens itself out)? And does playing the untouched ones — or the most
 *     hit ones — match more numbers on the following nights?
 *  2. The fleet. A record is only a survivor if nobody counts the planes that
 *     did not come back: how good does the best of K players look after a
 *     year when every one of them has exactly the chance of the coverage
 *     they bought?
 *
 *   bun experiments/wald/wald.ts [--sims 5000] [--seed 1943] [--fair <seed> | --planted <seed> [--redraw 0.5]] [--out results.json]
 *                                [--balls "n n"] [--avoid "n n n"]   (on record for the next night: left out of its ticket)
 *
 * `--fair <seed>` replaces the real numbers by a fair machine's on the real
 * dates, `--planted <seed>` by a machine with a blind zone (a share `--redraw`
 * of the draws with three or more numbers up to 14 is drawn again). The script
 * was written and debugged with those two, and committed, before it was run
 * on the real draws.
 */
import { drawsFor, loadDataset, type Draw } from "../../src/baloto/dataset.ts";
import { makeRng } from "../../src/baloto/random.ts";

const N = 43;
const K = 5;
const BALLS = 16;
const QUINTETS = 962_598;
const P_THREE = 7_221 / QUINTETS; // three or more of the five numbers
const MATCH_MEAN = (K * K) / N;
const MATCH_VAR = K * (K / N) * ((N - K) / N) * ((N - K) / (N - 1));

const args = process.argv.slice(2);
const opt = (name: string, fallback?: string) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : fallback;
};
const SIMS = Number(opt("--sims", "5000"));
const SEED = Number(opt("--seed", "1943"));
const FAIR = opt("--fair");
const PLANTED = opt("--planted");
const REDRAW = Number(opt("--redraw", "0.5"));
const OUT = opt("--out");
// The ticket for the next night leaves out what is already on record for it (rules 2 and 5 across entries).
const list = (text?: string) => (text ?? "").split(/[\s,]+/).filter(Boolean).map(Number);
const AVOID_BALLS = new Set(list(opt("--balls")));
const AVOID_NUMBERS = new Set(list(opt("--avoid")));
const FIRST_NIGHT = 401; // the window every walk-forward test of the study uses

type Plain = { date: string; main: number[]; ball: number };

const choose = (n: number, k: number) => {
  let r = 1;
  for (let i = 1; i <= k; i++) r = (r * (n - k + i)) / i;
  return Math.round(r);
};

function fairDraw(rng: () => number, date: string): Plain {
  const pool = Array.from({ length: N }, (_, i) => i + 1);
  for (let i = 0; i < K; i++) {
    const j = i + Math.floor(rng() * (N - i));
    [pool[i], pool[j]] = [pool[j]!, pool[i]!];
  }
  return { date, main: pool.slice(0, K).sort((a, b) => a - b), ball: 1 + Math.floor(rng() * BALLS) };
}

// ── 1a. Combinations never drawn ────────────────────────────────────────────

const SIZES = [2, 3, 4] as const;
const SPACE = { 2: N * N, 3: N ** 3, 4: N ** 4 } as const;

/** Every k-subset of a sorted quintet as one integer. */
function subsets(main: number[], k: 2 | 3 | 4, out: number[]): number {
  let n = 0;
  const m = main.map((x) => x - 1);
  if (k === 2) {
    for (let a = 0; a < 5; a++) for (let b = a + 1; b < 5; b++) out[n++] = m[a]! * N + m[b]!;
  } else if (k === 3) {
    for (let a = 0; a < 5; a++)
      for (let b = a + 1; b < 5; b++) for (let c = b + 1; c < 5; c++) out[n++] = (m[a]! * N + m[b]!) * N + m[c]!;
  } else {
    for (let skip = 0; skip < 5; skip++) {
      let v = 0;
      for (let a = 0; a < 5; a++) if (a !== skip) v = v * N + m[a]!;
      out[n++] = v;
    }
  }
  return n;
}

/** Distinct k-subsets seen by each machine and by both, for k = 2, 3, 4. */
class Distinct {
  private stamp = 0;
  private seenB = SIZES.map((k) => new Int32Array(SPACE[k]));
  private seenR = SIZES.map((k) => new Int32Array(SPACE[k]));
  private seenAll = SIZES.map((k) => new Int32Array(SPACE[k]));
  private buf: number[] = new Array(10);

  count(baloto: Plain[], revancha: Plain[]): { baloto: number[]; revancha: number[]; both: number[] } {
    this.stamp++;
    const s = this.stamp;
    const res = { baloto: [0, 0, 0], revancha: [0, 0, 0], both: [0, 0, 0] };
    const feed = (draws: Plain[], own: Int32Array[], tally: number[]) => {
      for (const d of draws)
        SIZES.forEach((k, i) => {
          const n = subsets(d.main, k, this.buf);
          const mine = own[i]!;
          const all = this.seenAll[i]!;
          for (let j = 0; j < n; j++) {
            const v = this.buf[j]!;
            if (mine[v] !== s) {
              mine[v] = s;
              tally[i]!++;
            }
            if (all[v] !== s) {
              all[v] = s;
              res.both[i]!++;
            }
          }
        });
    };
    feed(baloto, this.seenB, res.baloto);
    feed(revancha, this.seenR, res.revancha);
    return res;
  }
}

/** Expected number of k-subsets a fair machine leaves untouched after n draws. */
const expectedUnseen = (k: number, n: number) => choose(N, k) * (1 - choose(N - k, K - k) / choose(N, K)) ** n;

// ── 1b. The number × ball board ─────────────────────────────────────────────

function boardStatistic(draws: Plain[], balls: number[]): { pearson: number; empty: number } {
  const cell = new Float64Array(N * BALLS);
  const row = new Float64Array(N);
  const col = new Float64Array(BALLS);
  draws.forEach((d, t) => {
    const b = balls[t]! - 1;
    col[b]!++;
    for (const x of d.main) {
      cell[(x - 1) * BALLS + b]!++;
      row[x - 1]!++;
    }
  });
  let pearson = 0;
  let empty = 0;
  for (let i = 0; i < N; i++)
    for (let j = 0; j < BALLS; j++) {
      const e = (row[i]! * col[j]!) / draws.length;
      const o = cell[i * BALLS + j]!;
      if (o === 0) empty++;
      if (e > 0) pearson += (o - e) ** 2 / e;
    }
  return { pearson, empty };
}

function boardTest(draws: Plain[], rng: () => number, sims: number) {
  const balls = draws.map((d) => d.ball);
  const real = boardStatistic(draws, balls);
  let atLeast = 0;
  let sum = 0;
  let sumSq = 0;
  let emptySum = 0;
  const shuffled = balls.slice();
  for (let s = 0; s < sims; s++) {
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j]!, shuffled[i]!];
    }
    const st = boardStatistic(draws, shuffled);
    if (st.pearson >= real.pearson) atLeast++;
    sum += st.pearson;
    sumSq += st.pearson ** 2;
    emptySum += st.empty;
  }
  const mean = sum / sims;
  return {
    pearson: real.pearson,
    emptyCells: real.empty,
    shuffledMean: mean,
    shuffledSd: Math.sqrt(sumSq / sims - mean ** 2),
    shuffledEmptyCells: emptySum / sims,
    p: (atLeast + 1) / (sims + 1),
  };
}

// ── 1c. Playing where the holes are missing, walk-forward ───────────────────

type Rule = "never-hit" | "most-hit" | "least-hit-exact";

/**
 * A quintet built one number at a time from the counts of every draw before
 * the night, both machines together (a ticket plays both draws): the pair
 * that came out together least (most) often, then three times the number that
 * adds the fewest (most) already-drawn triples, then pairs, then appearances,
 * then the lowest number. The ball is the one that came out least (most)
 * often next to those five numbers. `least-hit-exact` looks at every quintet
 * instead (see `exact`).
 */
class History {
  single = new Int32Array(N);
  pair = new Int32Array(N * N);
  triple = new Int32Array(N ** 3);
  board = new Int32Array(N * BALLS);
  ballCount = new Int32Array(BALLS);
  private buf: number[] = new Array(10);

  add(d: Plain) {
    for (const x of d.main) {
      this.single[x - 1]!++;
      this.board[(x - 1) * BALLS + d.ball - 1]!++;
    }
    this.ballCount[d.ball - 1]!++;
    let n = subsets(d.main, 2, this.buf);
    for (let j = 0; j < n; j++) this.pair[this.buf[j]!]!++;
    n = subsets(d.main, 3, this.buf);
    for (let j = 0; j < n; j++) this.triple[this.buf[j]!]!++;
  }

  private pairAt(a: number, b: number) {
    return a < b ? this.pair[a * N + b]! : this.pair[b * N + a]!;
  }
  private tripleAt(a: number, b: number, c: number) {
    const [x, y, z] = [a, b, c].sort((p, q) => p - q) as [number, number, number];
    return this.triple[(x * N + y) * N + z]!;
  }

  /**
   * The quintet whose ten triples have come out the fewest times, by looking
   * at every quintet (added 2027-01-01: the one-number-at-a-time rule above
   * does not reach the minimum). Ties: the fewest pair appearances, then the
   * fewest single appearances, then the first in order.
   */
  exact(avoidNumbers = new Set<number>(), avoidBalls = new Set<number>()): { main: number[]; ball: number } {
    const ok: number[] = [];
    for (let x = 0; x < N; x++) if (!avoidNumbers.has(x + 1)) ok.push(x);
    const T = this.triple;
    const P = this.pair;
    const S = this.single;
    const n = ok.length;
    let best = Infinity;
    let bestPair = Infinity;
    let bestSingle = Infinity;
    let chosen: number[] = [];
    for (let i = 0; i < n; i++) {
      const a = ok[i]!;
      for (let j = i + 1; j < n; j++) {
        const b = ok[j]!;
        const ab = (a * N + b) * N;
        for (let k = j + 1; k < n; k++) {
          const c = ok[k]!;
          const t3 = T[ab + c]!;
          if (t3 > best) continue;
          const ac = (a * N + c) * N;
          const bc = (b * N + c) * N;
          for (let l = k + 1; l < n; l++) {
            const d = ok[l]!;
            const t4 = t3 + T[ab + d]! + T[ac + d]! + T[bc + d]!;
            if (t4 > best) continue;
            const ad = (a * N + d) * N;
            const bd = (b * N + d) * N;
            const cd = (c * N + d) * N;
            for (let m = l + 1; m < n; m++) {
              const e = ok[m]!;
              const t5 = t4 + T[ab + e]! + T[ac + e]! + T[ad + e]! + T[bc + e]! + T[bd + e]! + T[cd + e]!;
              if (t5 > best) continue;
              const pairs =
                P[a * N + b]! + P[a * N + c]! + P[a * N + d]! + P[a * N + e]! + P[b * N + c]! +
                P[b * N + d]! + P[b * N + e]! + P[c * N + d]! + P[c * N + e]! + P[d * N + e]!;
              const singles = S[a]! + S[b]! + S[c]! + S[d]! + S[e]!;
              if (t5 < best || pairs < bestPair || (pairs === bestPair && singles < bestSingle)) {
                best = t5;
                bestPair = pairs;
                bestSingle = singles;
                chosen = [a, b, c, d, e];
              }
            }
          }
        }
      }
    }
    return { main: chosen.map((x) => x + 1), ball: this.ballFor(chosen, 1, avoidBalls) + 1 };
  }

  /** The ball that came out least (sign 1) or most (sign −1) often next to these numbers. */
  private ballFor(chosen: number[], sign: number, avoidBalls: Set<number>): number {
    let best: number[] | null = null;
    let ball = 0;
    for (let b = 0; b < BALLS; b++) {
      if (avoidBalls.has(b + 1)) continue;
      let c = 0;
      for (const x of chosen) c += this.board[x * BALLS + b]!;
      const key = [sign * c, sign * this.ballCount[b]!, b];
      let better = !best;
      if (best) {
        for (let i = 0; i < key.length; i++)
          if (key[i] !== best[i]) {
            better = key[i]! < best[i]!;
            break;
          }
      }
      if (better) {
        best = key;
        ball = b;
      }
    }
    return ball;
  }

  /** How many times the ten triples of a quintet have come out, all together. */
  triplesDrawn(main: number[]): number {
    const n = subsets([...main].sort((p, q) => p - q), 3, this.buf);
    let total = 0;
    for (let j = 0; j < n; j++) total += this.triple[this.buf[j]!]!;
    return total;
  }

  ticket(rule: Rule, avoidNumbers = new Set<number>(), avoidBalls = new Set<number>()): { main: number[]; ball: number } {
    if (rule === "least-hit-exact") return this.exact(avoidNumbers, avoidBalls);
    const sign = rule === "never-hit" ? 1 : -1;
    const better = (a: number[], b: number[]) => {
      for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i]! < b[i]!;
      return false;
    };
    let best: number[] | null = null;
    let chosen: number[] = [];
    for (let a = 0; a < N; a++)
      for (let b = a + 1; b < N; b++) {
        if (avoidNumbers.has(a + 1) || avoidNumbers.has(b + 1)) continue;
        const key = [sign * this.pair[a * N + b]!, sign * (this.single[a]! + this.single[b]!), a, b];
        if (!best || better(key, best)) {
          best = key;
          chosen = [a, b];
        }
      }
    while (chosen.length < K) {
      best = null;
      let pick = -1;
      for (let x = 0; x < N; x++) {
        if (chosen.includes(x) || avoidNumbers.has(x + 1)) continue;
        let t = 0;
        let p = 0;
        for (let i = 0; i < chosen.length; i++) {
          p += this.pairAt(chosen[i]!, x);
          for (let j = i + 1; j < chosen.length; j++) t += this.tripleAt(chosen[i]!, chosen[j]!, x);
        }
        const key = [sign * t, sign * p, sign * this.single[x]!, x];
        if (!best || better(key, best)) {
          best = key;
          pick = x;
        }
      }
      chosen.push(pick);
    }
    const ball = this.ballFor(chosen, sign, avoidBalls);
    return { main: chosen.map((x) => x + 1).sort((a, b) => a - b), ball: ball + 1 };
  }
}

function walkForward(baloto: Plain[], revancha: Plain[]) {
  const byDate = new Map<string, { baloto?: Plain; revancha?: Plain }>();
  for (const d of baloto) byDate.set(d.date, { ...byDate.get(d.date), baloto: d });
  for (const d of revancha) byDate.set(d.date, { ...byDate.get(d.date), revancha: d });
  const dates = [...byDate.keys()].sort();
  const history = new History();
  const rules: Rule[] = ["never-hit", "most-hit", "least-hit-exact"];
  type Tally = { draws: number; matches: number; three: number; ballHits: number; best: number; changed: number; last: string; tripleHits: number; clean: number };
  const score = Object.fromEntries(
    rules.map((r) => [r, { draws: 0, matches: 0, three: 0, ballHits: 0, best: 0, changed: 0, last: "", tripleHits: 0, clean: 0 }]),
  ) as Record<Rule, Tally>;
  let paired = 0;
  let nights = 0;
  let first = "";
  let last = "";
  for (const date of dates) {
    const night = byDate.get(date)!;
    if (night.baloto && night.revancha) {
      paired++;
      if (paired >= FIRST_NIGHT) {
        nights++;
        first ||= date;
        last = date;
        for (const rule of rules) {
          const t = history.ticket(rule);
          const s = score[rule];
          const text = `${t.main.join(" ")} + ${t.ball}`;
          if (s.last && s.last !== text) s.changed++;
          s.last = text;
          const hits = history.triplesDrawn(t.main);
          s.tripleHits += hits;
          if (hits === 0) s.clean++;
          for (const d of [night.baloto, night.revancha]) {
            const m = d.main.filter((x) => t.main.includes(x)).length;
            s.draws++;
            s.matches += m;
            if (m >= 3) s.three++;
            if (m > s.best) s.best = m;
            if (d.ball === t.ball) s.ballHits++;
          }
        }
      }
    }
    if (night.baloto) history.add(night.baloto);
    if (night.revancha) history.add(night.revancha);
  }
  const out = rules.map((rule) => {
    const s = score[rule];
    return {
      rule,
      draws: s.draws,
      matchesPerDraw: s.matches / s.draws,
      matchesZ: (s.matches - s.draws * MATCH_MEAN) / Math.sqrt(s.draws * MATCH_VAR),
      threeOrMore: s.three,
      threeOrMoreExpected: s.draws * P_THREE,
      bestMatch: s.best,
      ballHits: s.ballHits,
      ballExpected: s.draws / BALLS,
      ballZ: (s.ballHits - s.draws / BALLS) / Math.sqrt((s.draws * 15) / 256),
      nightsTicketChanged: s.changed,
      meanTripleDrawsInTicket: s.tripleHits / nights,
      nightsWithNoTripleEverDrawn: s.clean,
      ticketForNextNight: history.ticket(rule, AVOID_NUMBERS, AVOID_BALLS),
      tripleDrawsInNextTicket: history.triplesDrawn(history.ticket(rule, AVOID_NUMBERS, AVOID_BALLS).main),
    };
  });
  return { nights, first, last, rules: out };
}

// ── 2. The fleet ────────────────────────────────────────────────────────────

/** The record the best of `players` reaches in half of all fair years. */
function bestOfFleet(players: number, nights: number, p: number) {
  const logC = (n: number, k: number) => {
    let s = 0;
    for (let i = 1; i <= k; i++) s += Math.log(n - k + i) - Math.log(i);
    return s;
  };
  let cdf = 0;
  for (let m = 0; m <= nights; m++) {
    cdf += Math.exp(logC(nights, m) + m * Math.log(p) + (nights - m) * Math.log(1 - p));
    // P(max ≤ m) = cdf^players; the median of the maximum is the first m that reaches one half.
    if (players * Math.log(Math.min(cdf, 1)) >= Math.log(0.5)) return m;
  }
  return nights;
}

// ── Run ─────────────────────────────────────────────────────────────────────

const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bun src/index.ts baloto update` first.");
const plain = (d: Draw): Plain => ({ date: d.date, main: [...d.main].sort((a, b) => a - b), ball: d.super });
let baloto = drawsFor(dataset, "baloto").map(plain);
let revancha = drawsFor(dataset, "revancha").map(plain);
if (FAIR !== undefined) {
  const rng = makeRng(Number(FAIR));
  baloto = baloto.map((d) => fairDraw(rng, d.date));
  revancha = revancha.map((d) => fairDraw(rng, d.date));
}
if (PLANTED !== undefined) {
  // A machine with a blind zone: a share of the draws with three or more numbers up to 14 is drawn again.
  const rng = makeRng(Number(PLANTED));
  const zone = (date: string) => {
    for (;;) {
      const d = fairDraw(rng, date);
      if (d.main.filter((x) => x <= 14).length < 3 || rng() >= REDRAW) return d;
    }
  };
  baloto = baloto.map((d) => zone(d.date));
  revancha = revancha.map((d) => zone(d.date));
}
const label =
  PLANTED !== undefined
    ? `PLANTED BLIND ZONE (seed ${PLANTED}, ${REDRAW} of its draws drawn again) on the real dates`
    : FAIR !== undefined
      ? `FAIR MACHINE (seed ${FAIR}) on the real dates`
      : "real draws";
console.log(`Wald's question on Baloto — ${label}`);
console.log(
  `Baloto ${baloto.length} draws (${baloto[0]!.date} to ${baloto.at(-1)!.date}), Revancha ${revancha.length} ` +
    `(${revancha[0]!.date} to ${revancha.at(-1)!.date}); ${SIMS} fair histories, seed ${SEED}\n`,
);

// 1a
const rng = makeRng(SEED);
const counter = new Distinct();
const realDistinct = counter.count(baloto, revancha);
const groups = ["baloto", "revancha", "both"] as const;
const sims = { baloto: SIZES.map(() => [] as number[]), revancha: SIZES.map(() => [] as number[]), both: SIZES.map(() => [] as number[]) };
for (let s = 0; s < SIMS; s++) {
  const fb = baloto.map((d) => fairDraw(rng, d.date));
  const fr = revancha.map((d) => fairDraw(rng, d.date));
  const c = counter.count(fb, fr);
  for (const g of groups) SIZES.forEach((_, i) => sims[g][i]!.push(c[g][i]!));
}
const lengths = { baloto: baloto.length, revancha: revancha.length, both: baloto.length + revancha.length };
const names = { 2: "pairs", 3: "triples", 4: "quadruples" } as const;
const never: unknown[] = [];
console.log("1a. Combinations of numbers never drawn (a blind zone leaves more than a fair machine; evening-out leaves fewer)");
console.log("machine    size         total   never drawn   fair machine (exact mean; simulated ± sd)   fair histories with as many or more / as few or fewer");
for (const g of groups)
  SIZES.forEach((k, i) => {
    const total = choose(N, k);
    const unseen = total - realDistinct[g][i]!;
    const fair = sims[g][i]!.map((x) => total - x);
    const mean = fair.reduce((a, b) => a + b, 0) / fair.length;
    const sd = Math.sqrt(fair.reduce((a, b) => a + (b - mean) ** 2, 0) / fair.length);
    const more = (fair.filter((x) => x >= unseen).length + 1) / (fair.length + 1);
    const fewer = (fair.filter((x) => x <= unseen).length + 1) / (fair.length + 1);
    const exact = expectedUnseen(k, lengths[g]);
    never.push({ machine: g, size: k, total, neverDrawn: unseen, fairExact: exact, fairMean: mean, fairSd: sd, shareAsManyOrMore: more, shareAsFewOrFewer: fewer });
    console.log(
      `${g.padEnd(10)} ${names[k].padEnd(11)} ${String(total).padStart(6)}   ${String(unseen).padStart(11)}   ` +
        `${exact.toFixed(1).padStart(9)}; ${mean.toFixed(1)} ± ${sd.toFixed(1)}`.padEnd(42) +
        `   ${(100 * more).toFixed(1)} % / ${(100 * fewer).toFixed(1)} %`,
    );
  });

// repeated quintets, both machines together
const seenQuintet = new Map<string, number>();
for (const d of [...baloto, ...revancha]) seenQuintet.set(d.main.join(" "), (seenQuintet.get(d.main.join(" ")) ?? 0) + 1);
let repeatedPairs = 0;
for (const c of seenQuintet.values()) repeatedPairs += (c * (c - 1)) / 2;
const nAll = baloto.length + revancha.length;
const repeatedExpected = (nAll * (nAll - 1)) / 2 / QUINTETS;
console.log(
  `\nWhole quintets: ${seenQuintet.size} different ones drawn out of ${QUINTETS} (${((100 * seenQuintet.size) / QUINTETS).toFixed(2)} %); ` +
    `repeated ${repeatedPairs} time(s) against ${repeatedExpected.toFixed(2)} expected.`,
);

// 1b
console.log("\n1b. The number × ball board (688 cells): does a ball come out with some numbers more than with others?");
const board = { baloto: boardTest(baloto, rng, SIMS), revancha: boardTest(revancha, rng, SIMS) };
for (const g of ["baloto", "revancha"] as const) {
  const b = board[g];
  console.log(
    `${g.padEnd(10)} Pearson ${b.pearson.toFixed(1)} against ${b.shuffledMean.toFixed(1)} ± ${b.shuffledSd.toFixed(1)} with the balls shuffled among the draws ` +
      `(p = ${b.p.toFixed(3)}); empty cells ${b.emptyCells} against ${b.shuffledEmptyCells.toFixed(1)}`,
  );
}

// 1c
const wf = walkForward(baloto, revancha);
console.log(
  `\n1c. Playing where the holes are missing, walk-forward: ${wf.nights} nights (${wf.first} to ${wf.last}), one ticket on both draws; ` +
    `chance ${MATCH_MEAN.toFixed(4)} matches a draw, ball 1 in 16`,
);
for (const r of wf.rules)
  console.log(
    `${r.rule.padEnd(16)} ${r.matchesPerDraw.toFixed(4)} matches a draw (z ${r.matchesZ >= 0 ? "+" : ""}${r.matchesZ.toFixed(2)}); ` +
      `three or more ${r.threeOrMore} against ${r.threeOrMoreExpected.toFixed(1)} (best ${r.bestMatch}); ` +
      `ball ${r.ballHits} against ${r.ballExpected.toFixed(1)} (z ${r.ballZ >= 0 ? "+" : ""}${r.ballZ.toFixed(2)}); ` +
      `ticket changed on ${r.nightsTicketChanged} of ${wf.nights - 1} nights; its ten triples had come out ${r.meanTripleDrawsInTicket.toFixed(2)} times on average ` +
      `(none on ${r.nightsWithNoTripleEverDrawn} nights); next: ${r.ticketForNextNight.main.join(" ")} + ${r.ticketForNextNight.ball} ` +
      `(its ten triples have come out ${r.tripleDrawsInNextTicket} times)`,
  );

// 2
const P_NIGHT = 1 - (1 - 2 / 16) ** 2;
const YEAR = 156;
console.log(
  `\n2. The fleet: ${YEAR} nights, two tickets with distinct balls and Revancha (${(100 * P_NIGHT).toFixed(2)} % a night, ${(YEAR * P_NIGHT).toFixed(1)} nights expected)`,
);
const fleet = [1, 1_000, 100_000, 1_000_000].map((players) => ({ players, bestNights: bestOfFleet(players, YEAR, P_NIGHT) }));
for (const f of fleet)
  console.log(
    `best of ${String(f.players).padStart(9)} player(s): ${f.bestNights} nights with the Súper Balota (${((100 * f.bestNights) / YEAR).toFixed(1)} % of nights) in half of all fair years`,
  );

if (OUT) {
  await Bun.write(
    OUT,
    JSON.stringify(
      {
        data: PLANTED !== undefined ? `planted blind zone, seed ${PLANTED}, redraw ${REDRAW}` : FAIR !== undefined ? `fair machine, seed ${FAIR}` : "real",
        baloto: { draws: baloto.length, from: baloto[0]!.date, to: baloto.at(-1)!.date },
        revancha: { draws: revancha.length, from: revancha[0]!.date, to: revancha.at(-1)!.date },
        sims: SIMS,
        seed: SEED,
        neverDrawn: never,
        quintets: { different: seenQuintet.size, repeated: repeatedPairs, repeatedExpected },
        board,
        walkForward: wf,
        fleet,
      },
      null,
      1,
    ) + "\n",
  );
  console.log(`\n-> ${OUT}`);
}
