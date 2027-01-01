/**
 * Is some Súper Balota running hot right now, in either machine?
 *
 * The largest deviation over 16 balls, 8 trailing windows (the last 20 … 300
 * draws) and both machines, against fair histories searched in exactly the
 * same way — so the figure printed is the probability that a fair pair of
 * machines shows a run at least as hot as the hottest one found, not the
 * probability of that one cell.
 *
 *   bun experiments/trailing-scan/scan.ts [simulations = 40000]
 */
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";
import { makeRng, randInt } from "../../src/baloto/random.ts";
import { SUPER_POOL } from "../../src/baloto/rules.ts";

const WINDOWS = [20, 30, 50, 75, 100, 150, 200, 300];
const sims = Number.parseInt(process.argv[2] ?? "40000", 10);

interface Run { z: number; ball: number; window: number; count: number }

function hottest(supers: number[]): Run {
  let best: Run = { z: -Infinity, ball: 0, window: 0, count: 0 };
  for (const window of WINDOWS) {
    const counts = new Array<number>(SUPER_POOL).fill(0);
    for (const s of supers.slice(-window)) counts[s - 1]!++;
    const expected = window / SUPER_POOL;
    const sd = Math.sqrt(window * (1 / SUPER_POOL) * (1 - 1 / SUPER_POOL));
    counts.forEach((count, i) => {
      const z = (count - expected) / sd;
      if (z > best.z) best = { z, ball: i + 1, window, count };
    });
  }
  return best;
}

const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bancolombia baloto update` first.");
const baloto = drawsFor(dataset, "baloto").map((d) => d.super);
const revancha = drawsFor(dataset, "revancha").map((d) => d.super);
const b = hottest(baloto);
const r = hottest(revancha);
const observed = Math.max(b.z, r.z);

const rng = makeRng(77);
const longest = WINDOWS[WINDOWS.length - 1]!;
const fair = () => Array.from({ length: longest }, () => 1 + randInt(rng, SUPER_POOL));
let atLeast = 0;
for (let s = 0; s < sims; s++) if (Math.max(hottest(fair()).z, hottest(fair()).z) >= observed) atLeast++;

const say = (name: string, run: Run, other: number[]) =>
  console.log(
    `${name}: ball ${run.ball} came out ${run.count} times in the last ${run.window} draws ` +
      `(${(run.window / SUPER_POOL).toFixed(1)} expected, z ${run.z.toFixed(2)}); ` +
      `in the other machine, ${other.slice(-run.window).filter((s) => s === run.ball).length} times in its last ${run.window}`,
  );
console.log(`${baloto.length} Baloto and ${revancha.length} Revancha draws, up to ${drawsFor(dataset, "baloto").at(-1)!.date}`);
say("Baloto", b, revancha);
say("Revancha", r, baloto);
console.log(
  `A fair pair of machines shows a trailing run at least as hot as z ${observed.toFixed(2)} in ` +
    `${((100 * atLeast) / sims).toFixed(1)} % of histories (${sims} simulated, same search).`,
);
