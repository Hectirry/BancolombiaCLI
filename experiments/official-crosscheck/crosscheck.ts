/**
 * Cross-check of the dataset against the operator's own paginated history.
 *
 * baloto.com/resultados?page=N lists ten rows a page, both games, back to draw
 * 2081 (2021-05-01). `source.ts` already reads those rows
 * (`parseOfficialIndexPage`); this walks every page and compares each row with
 * the draw the dataset holds for that date and game. The archive the dataset
 * was built from and the operator's site are independent publishers, so every
 * agreement is a confirmation and every difference a row to look at.
 *
 *   bun experiments/official-crosscheck/crosscheck.ts [out.json] [firstPage=1] [lastPage=200] [--fix]
 *
 * With --fix, every row that differs is read again from the operator's detail
 * page for that draw (numbers and prize table) and handed to `reconcileDraws`,
 * the dataset's own rule for sources that disagree: a version backed by the
 * operator's prize table outranks the archive, and the disagreement is kept in
 * the dataset's conflict list. Nothing is typed in by hand. The dataset is
 * rebuilt from the archive on a fresh container, so run this again after
 * `baloto update --full`.
 */
import { writeFileSync } from "node:fs";
import { appendConflicts, drawsFor, loadDataset, reconcileDraws, saveDataset, type Draw, type Game } from "../../src/baloto/dataset.ts";
import { OFFICIAL_SOURCE, fetchOfficialDetail, officialDetailToDraw, parseOfficialIndexPage, type OfficialIndexRow } from "../../src/baloto/source.ts";

const args = process.argv.slice(2).filter((a) => a !== "--fix");
const fix = process.argv.includes("--fix");
const out = args[0];
const first = Number(args[1] ?? 1);
const last = Number(args[2] ?? 200);

async function page(n: number): Promise<OfficialIndexRow[]> {
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      const res = await fetch(`${OFFICIAL_SOURCE}/resultados?page=${n}`, { headers: { "user-agent": "Mozilla/5.0 (compatible; results-check)" } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return parseOfficialIndexPage(await res.text()).rows;
    } catch (err) {
      if (attempt === 3) throw err;
      await new Promise((r) => setTimeout(r, 1000 * 2 ** attempt));
    }
  }
  return [];
}

const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bancolombia baloto update` first.");
const mine: Draw[] = [...drawsFor(dataset, "baloto"), ...drawsFor(dataset, "revancha")];   // the cleaned draws every tool reads
const held = new Map<string, Draw>();
for (const d of mine) held.set(`${d.date}|${d.game}`, d);

const official = new Map<string, OfficialIndexRow>();
let pages = 0;
for (let n = first; n <= last; n++) {
  const rows = await page(n);
  if (rows.length === 0) break;
  pages++;
  for (const row of rows) official.set(`${row.date}|${row.game}`, row);
  if (n % 20 === 0) console.error(`page ${n}: ${official.size} rows so far`);
  await new Promise((r) => setTimeout(r, 250));
}

const same = (a: number[], b: number[]) => a.length === b.length && [...a].sort((x, y) => x - y).every((v, i) => v === [...b].sort((x, y) => x - y)[i]);
const differences: { date: string; game: Game; index: number; official: string; dataset: string | null }[] = [];
let agree = 0;
for (const [key, row] of official) {
  const mine = held.get(key);
  const show = (m: number[], s: number) => `${m.join(" ")} + ${s}`;
  if (mine && same(mine.main, row.main) && mine.super === row.super) agree++;
  else differences.push({ date: row.date, game: row.game, index: row.index, official: show(row.main, row.super), dataset: mine ? show(mine.main, mine.super) : null });
}
const dates = [...official.values()].map((r) => r.date).sort();
const indices = [...official.values()].map((r) => r.index);
const inRange = mine.filter((d) => d.date >= dates[0]! && d.date <= dates[dates.length - 1]!);
const missingOnSite = inRange.filter((d) => !official.has(`${d.date}|${d.game}`)).map((d) => `${d.date} ${d.game}`);
const report = {
  pages, officialRows: official.size, firstDate: dates[0], lastDate: dates[dates.length - 1],
  firstIndex: Math.min(...indices), lastIndex: Math.max(...indices),
  agree, differences, datasetRowsInRange: inRange.length, datasetRowsNotOnSite: missingOnSite,
};
console.log(`${pages} pages, ${official.size} official rows, draws ${report.firstIndex}–${report.lastIndex}, ${report.firstDate} to ${report.lastDate}`);
console.log(`identical to the dataset: ${agree}; different or absent: ${differences.length}; dataset rows in that range not on the site: ${missingOnSite.length}`);
for (const d of differences.slice(0, 20)) console.log(`  ${d.date} ${d.game} #${d.index}: official ${d.official} | dataset ${d.dataset ?? "absent"}`);
if (out) writeFileSync(out, JSON.stringify(report, null, 1));

if (fix && differences.length > 0) {
  const incoming: Draw[] = [];
  for (const index of new Set(differences.map((d) => d.index))) {
    const detail = await fetchOfficialDetail(index);
    incoming.push(officialDetailToDraw(detail.baloto), officialDetailToDraw(detail.revancha));
  }
  const merged = reconcileDraws(dataset.draws, incoming);
  for (const c of merged.conflicts) console.log(`  ${c.date} ${c.game}: kept ${c.kept.join(" ")} (${c.keptProvenance}), rejected ${c.rejected.join(" ")} (${c.rejectedProvenance}) — ${c.reason}`);
  const conflicts = appendConflicts(dataset.conflicts, merged.conflicts);
  await saveDataset({ ...dataset, draws: merged.draws, ...(conflicts.length > 0 ? { conflicts } : {}), updatedAt: new Date().toISOString() });
  console.log(`dataset saved: ${merged.conflicts.length} disagreement(s) settled by the operator's detail page`);
}
