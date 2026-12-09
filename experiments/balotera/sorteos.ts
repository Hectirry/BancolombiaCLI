/**
 * A numbered list of simulated draws, written before anybody picks from it.
 *
 * The owner asked (2026-12-08) for 1 000 random draws from the simulated air
 * machine, to name afterwards the number of the one he wants. Each entry is a
 * complete Baloto draw on the page's settings — five balls from the 43-ball
 * machine, then one from the 16-ball machine, 2.5 s of mixing, sphere — and
 * the seeds come from a stream started by 32 bits of operating-system entropy,
 * so nobody chose the list, its author included. The base seed is written in
 * the file and reproduces it in the same engine (Bun, Node and Chromium differ
 * in the last bit of sin, cos and exp, and a last bit changes every ball: see
 * README.md).
 *
 * This is a way of choosing a ticket, not a selection criterion: draw number N
 * of this list is exactly as likely to come out of the real machine as any
 * other combination. It is the simulator's version of an automatic ticket.
 *
 *   bun experiments/balotera/sorteos.ts <count> <out path without extension> [base seed]
 *
 * Writes <out>.json (everything, seeds and extraction order included) and
 * <out>.txt (one line per draw, numbers in ascending order as results are
 * published).
 */
import { writeFileSync } from "node:fs";
import { draw, mulberry } from "./balotera.ts";

const [countArg, outArg, seedArg] = process.argv.slice(2);
const count = Number.parseInt(countArg ?? "", 10);
if (!Number.isInteger(count) || count < 1 || !outArg) {
  console.error("usage: bun experiments/balotera/sorteos.ts <count> <out path without extension> [base seed]");
  process.exit(1);
}
const baseSeed = seedArg !== undefined ? Number(seedArg) >>> 0 : crypto.getRandomValues(new Uint32Array(1))[0]!;
const settings = { machine: "esfera", mixSeconds: 2.5, secondsBetweenBalls: 1 } as const;

interface SimulatedDraw {
  /** Position in the list, from 1: the number the owner names. */
  n: number;
  seed: number;
  /** The five main numbers in the order the machine released them. */
  order: number[];
  /** The same five, ascending. */
  main: number[];
  super: number;
}

const stream = mulberry(baseSeed);
const draws: SimulatedDraw[] = [];
/** Seeds whose draw did not finish inside the simulator's two-minute limit; they take no place in the list. */
const unfinished: number[] = [];
const started = performance.now();
while (draws.length < count) {
  const seed = Math.floor(stream() * 4294967296);
  const r = draw(seed, { shape: settings.machine, mix: settings.mixSeconds, gap: settings.secondsBetweenBalls });
  const complete = r.main.length === 5 && new Set(r.main).size === 5 && r.sup >= 1 && r.sup <= 16;
  if (!complete) {
    unfinished.push(seed);
    continue;
  }
  draws.push({ n: draws.length + 1, seed, order: r.main, main: [...r.main].sort((a, b) => a - b), super: r.sup });
}

const two = (v: number) => String(v).padStart(2, "0");
const line = (d: SimulatedDraw) =>
  `${String(d.n).padStart(String(count).length, "0")}  ${d.main.map(two).join(" ")} + ${two(d.super)}`;
const generatedAt = new Date().toISOString();
const seedSource = seedArg !== undefined ? "given on the command line" : "operating-system entropy";
const header = { generatedAt, engine: `bun ${Bun.version}`, baseSeed, seedSource, settings, count, unfinishedSeeds: unfinished };

writeFileSync(`${outArg}.json`, `${JSON.stringify({ ...header, draws }, null, 1)}\n`);
writeFileSync(
  `${outArg}.txt`,
  [
    `# ${count} sorteos de la balotera simulada (experiments/balotera), generados el ${generatedAt}`,
    `# semilla base ${baseSeed} (${seedArg !== undefined ? "dada a mano" : "entropía del sistema"}), ${header.engine}; balotera esférica, ${settings.mixSeconds} s de mezcla`,
    "# número de sorteo, cinco números en orden ascendente + Súper Balota",
    ...draws.map(line),
    "",
  ].join("\n"),
);

// A fair machine by construction: say so with the counts, as analyse.ts does for the large batches.
const chi2 = (counts: number[], expected: number) => counts.reduce((a, c) => a + (c - expected) ** 2 / expected, 0);
const mains = new Array<number>(43).fill(0);
const supers = new Array<number>(16).fill(0);
for (const d of draws) {
  for (const m of d.main) mains[m - 1]!++;
  supers[d.super - 1]!++;
}
const seen = new Set(draws.map((d) => `${d.main.join("-")}+${d.super}`));
console.log(
  `${count} draws in ${((performance.now() - started) / 1000).toFixed(0)} s, base seed ${baseSeed}, ${unfinished.length} unfinished seed(s) skipped`,
);
console.log(
  `main numbers χ²(42) = ${chi2(mains, (count * 5) / 43).toFixed(1)} (42 ± 9 if fair); ` +
    `Súper Balota χ²(15) = ${chi2(supers, count / 16).toFixed(1)} (15 ± 5.5 if fair); ` +
    `${seen.size} distinct combinations`,
);
console.log(`first: ${line(draws[0]!)} | last: ${line(draws[draws.length - 1]!)}`);
