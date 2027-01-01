/**
 * The history handed to the fresh agent: every valid draw of both machines as
 * a plain CSV, through `drawsFor`, so that archive artefacts are left out.
 *
 *   bun experiments/naive/export.ts <sorteos.csv>
 */
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";

const out = process.argv[2];
if (!out) throw new Error("usage: bun experiments/naive/export.ts <sorteos.csv>");
const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bun src/index.ts baloto update` first.");
const rows: string[] = [];
for (const game of ["baloto", "revancha"] as const)
  for (const d of drawsFor(dataset, game)) rows.push([d.date, game, ...[...d.main].sort((a, b) => a - b), d.super].join(","));
rows.sort();
await Bun.write(out, "fecha,juego,n1,n2,n3,n4,n5,superbalota\n" + rows.join("\n") + "\n");
console.log(`${rows.length} draws, ${rows[0]!.slice(0, 10)} to ${rows[rows.length - 1]!.slice(0, 10)} -> ${out}`);
