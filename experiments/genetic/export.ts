/**
 * Writes both machines' cleaned history (the same draws every other tool
 * reads, through `drawsFor`) to a JSON file for the Python sidecars.
 *
 *   bun experiments/genetic/export.ts <out.json> [--since YYYY-MM-DD] [--all]
 *
 * By default only the nights on which BOTH machines have a draw are written,
 * so that index i of one list is the same night as index i of the other —
 * what every script that reads this file assumes. Since 2026-12-25 the
 * dataset starts on 2017-04-22 and the archive has no Revancha before
 * 2017-11-01, so Baloto has 55 nights that Revancha lacks; `--all` writes
 * every draw of each machine (lists of different length, not aligned).
 *
 * `--since 2018-01-03` reproduces the history every experiment archived
 * before 2026-12-25 was run on.
 */
import { writeFile } from "node:fs/promises";
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";

const args = process.argv.slice(2);
const flag = (name: string) => args.includes(name);
const option = (name: string) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
};
const out = args.find((a, i) => !a.startsWith("--") && args[i - 1] !== "--since");
if (!out) throw new Error("usage: bun experiments/genetic/export.ts <out.json> [--since YYYY-MM-DD] [--all]");
const since = option("--since") ?? "";
if (since && !/^\d{4}-\d{2}-\d{2}$/.test(since)) throw new Error(`--since wants YYYY-MM-DD, got "${since}"`);

const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bancolombia baloto update` first.");
const all = (game: "baloto" | "revancha") => drawsFor(dataset, game).filter((d) => d.date >= since);
let baloto = all("baloto");
let revancha = all("revancha");
if (!flag("--all")) {
  const both = new Set(revancha.map((d) => d.date));
  const mine = new Set(baloto.map((d) => d.date));
  baloto = baloto.filter((d) => both.has(d.date));
  revancha = revancha.filter((d) => mine.has(d.date));
  for (let i = 0; i < baloto.length; i++) {
    if (baloto[i]!.date !== revancha[i]?.date) throw new Error(`night ${i}: Baloto ${baloto[i]!.date} against Revancha ${revancha[i]?.date}`);
  }
}
const slim = (draws: typeof baloto) => draws.map((d) => ({ date: d.date, main: d.main, super: d.super }));
const data = { baloto: slim(baloto), revancha: slim(revancha) };
await writeFile(out, JSON.stringify(data));
console.log(
  `${data.baloto.length} Baloto draws (${data.baloto[0]!.date} to ${data.baloto.at(-1)!.date}) and ` +
    `${data.revancha.length} Revancha draws (${data.revancha[0]!.date} to ${data.revancha.at(-1)!.date})` +
    `${flag("--all") ? ", every draw of each machine" : ", same nights in both"} -> ${out}`,
);
