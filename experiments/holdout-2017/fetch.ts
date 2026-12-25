/**
 * The nights of 2017 that the dataset does not hold.
 *
 * The 5 of 43 + 1 of 16 game began on Saturday 2017-04-22 (the last 6-of-45
 * draw was Wednesday 2017-04-19), but until 2026-12-25 `FORMAT_START_DATE`
 * was 2018-01-03, so no tool in `src/baloto/` had read a draw of 2017. This
 * reads the 2017 page of the archive the dataset is built from, keeps the
 * nights from 2017-04-22 that are well-formed for the current game, and
 * writes them to a file of their own: at the time they were the only real
 * draws no rule here had been fitted on, which made them a holdout. They
 * were merged into the dataset after `holdout.py` had read them once.
 *
 *   bun experiments/holdout-2017/fetch.ts <out.json>
 */
import { writeFileSync } from "node:fs";
import { fetchYear } from "../../src/baloto/source.ts";

const FIRST = "2017-04-22";
const out = process.argv[2];
if (!out) throw new Error("usage: bun experiments/holdout-2017/fetch.ts <out.json>");

const wellFormed = (main: number[], ball: number) =>
  main.length === 5 && new Set(main).size === 5 && main.every((n, i) => Number.isInteger(n) && n >= 1 && n <= 43 && (i === 0 || n > main[i - 1]!)) &&
  Number.isInteger(ball) && ball >= 1 && ball <= 16;

const rows = (await fetchYear(2017)).filter((d) => d.date >= FIRST && d.date <= "2017-12-31");
const bad = rows.filter((d) => !wellFormed(d.main, d.super));
if (bad.length > 0) throw new Error(`${bad.length} rows from ${FIRST} do not fit 5 of 43 + 1 of 16: ${bad.map((d) => `${d.date} ${d.game}`).join(", ")}`);
const before = (await fetchYear(2017)).filter((d) => d.game === "baloto" && d.date < FIRST);
const pick = (game: string) => rows.filter((d) => d.game === game).sort((a, b) => a.date.localeCompare(b.date)).map((d) => ({ date: d.date, main: d.main, super: d.super }));
const data = { source: "https://resultados-de-loteria.com/baloto/resultados/2017", first: FIRST, baloto: pick("baloto"), revancha: pick("revancha") };
writeFileSync(out, JSON.stringify(data, null, 0));
const weekdays = new Set(data.baloto.map((d) => new Date(`${d.date}T12:00:00Z`).getUTCDay()));
console.log(`${data.baloto.length} Baloto nights ${data.baloto[0]!.date} to ${data.baloto.at(-1)!.date}, ${data.revancha.length} Revancha nights from ${data.revancha[0]?.date}; weekdays ${[...weekdays].join(",")}`);
console.log(`before ${FIRST}: ${before.length} Baloto rows, sixth number above 16 in ${before.filter((d) => d.super > 16).length} of them (the 6-of-45 game)`);
