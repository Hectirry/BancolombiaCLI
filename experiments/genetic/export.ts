/**
 * Writes both machines' cleaned history (the same draws every other tool
 * reads, through `drawsFor`) to a JSON file for `wf.py`.
 *
 *   bun experiments/genetic/export.ts <out.json>
 */
import { writeFile } from "node:fs/promises";
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";

const out = process.argv[2];
if (!out) throw new Error("usage: bun experiments/genetic/export.ts <out.json>");
const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bancolombia baloto update` first.");
const pick = (game: "baloto" | "revancha") => drawsFor(dataset, game).map((d) => ({ date: d.date, main: d.main, super: d.super }));
const data = { baloto: pick("baloto"), revancha: pick("revancha") };
await writeFile(out, JSON.stringify(data));
console.log(`${data.baloto.length} Baloto and ${data.revancha.length} Revancha draws, ${data.baloto[0]!.date} to ${data.baloto.at(-1)!.date} -> ${out}`);
