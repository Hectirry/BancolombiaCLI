/**
 * The picture for the owner: how many times every number and every Súper
 * Balota has come out over both machines, against what a fair machine leaves.
 * Writes a self-contained HTML page; the PNG is a screenshot of it.
 *
 *   bun experiments/wald/chart.ts <out.html>
 */
import { drawsFor, loadDataset } from "../../src/baloto/dataset.ts";
import { bonferroniZ } from "../../src/baloto/superball.ts";

const out = process.argv[2];
if (!out) throw new Error("usage: bun experiments/wald/chart.ts <out.html>");
const dataset = await loadDataset();
if (!dataset) throw new Error("No dataset: run `bun src/index.ts baloto update` first.");
const draws = [...drawsFor(dataset, "baloto"), ...drawsFor(dataset, "revancha")];
const n = draws.length;
const numbers = new Array(43).fill(0);
const balls = new Array(16).fill(0);
for (const d of draws) {
  for (const x of d.main) numbers[x - 1]++;
  balls[d.super - 1]++;
}
const MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const monthOf = (date: string) => `${MONTHS[Number(date.slice(5, 7)) - 1]} de ${date.slice(0, 4)}`;
const first = monthOf(draws.map((d) => d.date).sort()[0]!);
const last = monthOf(draws.map((d) => d.date).sort().at(-1)!);

const C = { surface: "#ffffff", text: "#191919", soft: "#666666", grid: "#e6e6e6", band: "#f2f2f2", bar: "#257de0" };
const es = (x: number) => x.toLocaleString("es-CO");

function panel(opts: {
  counts: number[];
  p: number;
  title: string;
  ticks: number[];
  yMax: number;
  top: number;
  slot: number;
  bar: number;
  labelEvery: (i: number) => boolean;
}): { svg: string; height: number; note: string } {
  const { counts, p, ticks, slot, bar } = opts;
  const k = counts.length;
  const mean = n * p;
  const sd = Math.sqrt(n * p * (1 - p));
  const z = bonferroniZ(k);
  const lo = mean - z * sd;
  const hi = mean + z * sd;
  const left = 46;
  const plotW = k * slot;
  const plotH = 210;
  const yMax = opts.yMax;
  const y = (v: number) => opts.top + 40 + plotH * (1 - v / yMax);
  const max = Math.max(...counts);
  const min = Math.min(...counts);
  let s = `<text x="0" y="${opts.top + 16}" class="h2">${opts.title}</text>`;
  let labels = "";
  s += `<rect x="${left}" y="${y(hi)}" width="${plotW}" height="${y(lo) - y(hi)}" fill="${C.band}"/>`;
  for (const t of ticks) {
    s += `<line x1="${left}" x2="${left + plotW}" y1="${y(t)}" y2="${y(t)}" stroke="${C.grid}" stroke-width="1"/>`;
    s += `<text x="${left - 8}" y="${y(t) + 5}" class="axis" text-anchor="end">${t}</text>`;
  }
  counts.forEach((c, i) => {
    const x = left + i * slot + (slot - bar) / 2;
    const r = Math.min(4, bar / 2);
    const top = y(c);
    const base = y(0);
    s += `<path d="M${x} ${base}V${top + r}q0 ${-r} ${r} ${-r}h${bar - 2 * r}q${r} 0 ${r} ${r}V${base}z" fill="${C.bar}"/>`;
    if (opts.labelEvery(i)) s += `<text x="${x + bar / 2}" y="${base + 18}" class="axis" text-anchor="middle">${i + 1}</text>`;
    if (c === max || c === min) labels += `<text x="${x + bar / 2}" y="${top - 6}" class="value" text-anchor="middle">${c}</text>`;
  });
  s += `<line x1="${left}" x2="${left + plotW}" y1="${y(mean)}" y2="${y(mean)}" stroke="${C.soft}" stroke-width="1.5" stroke-dasharray="6 4"/>`;
  s += `<text x="${left + plotW + 8}" y="${y(mean) - 3}" class="axis">Esperado</text>`;
  s += `<text x="${left + plotW + 8}" y="${y(mean) + 14}" class="axis">${es(Math.round(mean))}</text>`;
  s += labels;
  const hiNumber = counts.indexOf(max) + 1;
  const loNumber = counts.indexOf(min) + 1;
  const note =
    `Lo esperado es ${es(Math.round(mean))} (línea punteada). El que más ha salido: el ${hiNumber}, ${max} veces. ` +
    `El que menos: el ${loNumber}, ${min}. Una máquina limpia los deja a todos entre ${Math.round(lo)} y ${Math.round(hi)} (franja gris).`;
  return { svg: s, height: 40 + plotH + 28, note };
}

const W = 640;
const a = panel({
  counts: numbers,
  p: 5 / 43,
  title: "Veces que ha salido cada número (1 a 43)",
  ticks: [0, 100, 200, 300],
  yMax: 310,
  top: 0,
  slot: 12,
  bar: 8,
  labelEvery: (i) => i === 0 || (i + 1) % 5 === 0 || i === 42,
});
const gap = 86;
const b = panel({
  counts: balls,
  p: 1 / 16,
  title: "Veces que ha salido cada Súper Balota (1 a 16)",
  ticks: [0, 50, 100, 150],
  yMax: 175,
  top: a.height + gap,
  slot: 32,
  bar: 20,
  labelEvery: () => true,
});
const H = a.height + gap + b.height + 64;
const wrap = (text: string, yTop: number) => {
  const words = text.split(" ");
  const lines: string[] = [];
  let line = "";
  for (const w of words) {
    if ((line + " " + w).trim().length > 86) {
      lines.push(line.trim());
      line = w;
    } else line += " " + w;
  }
  lines.push(line.trim());
  return lines.map((l, i) => `<text x="0" y="${yTop + i * 19}" class="note">${l}</text>`).join("");
};
const html = `<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Baloto: dónde han caído los impactos</title>
<style>
  body { margin: 0; background: ${C.surface}; font-family: system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: ${C.text}; }
  .viz-root { width: ${W}px; padding: 24px 24px 12px; }
  h1 { font-size: 22px; line-height: 1.25; margin: 0 0 6px; font-weight: 650; }
  p.sub { font-size: 15px; line-height: 1.4; margin: 0 0 22px; color: ${C.soft}; }
  .h2 { font-size: 16px; font-weight: 600; fill: ${C.text}; }
  .axis { font-size: 13px; fill: ${C.soft}; }
  .value { font-size: 13px; font-weight: 600; fill: ${C.text}; stroke: ${C.surface}; stroke-width: 4px; paint-order: stroke; stroke-linejoin: round; }
  .note { font-size: 14px; fill: ${C.soft}; }
</style></head><body><div class="viz-root">
<h1>No hay zona sin impactos</h1>
<p class="sub">Baloto y Revancha juntos: ${es(n)} sorteos, de ${first} a ${last}. Cada barra es un número; su altura, las veces que ha salido.</p>
<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Veces que ha salido cada número y cada Súper Balota">
${a.svg}${wrap(a.note, a.height + 16)}
${b.svg}${wrap(b.note, a.height + gap + b.height + 16)}
</svg></div></body></html>`;
await Bun.write(out, html);
console.log(`${n} draws; numbers ${Math.min(...numbers)}–${Math.max(...numbers)}, balls ${Math.min(...balls)}–${Math.max(...balls)} -> ${out}`);
