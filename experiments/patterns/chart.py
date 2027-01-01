#!/usr/bin/env python3
"""
The picture for the owner: three familiar shapes of a combination, the share
of the real draws against the exact share of all 962 598 quintets.

  python3 -I chart.py <results.json> <out.html>

The PNG is a screenshot of the page.
"""
import json
import sys

C = {"surface": "#ffffff", "text": "#191919", "soft": "#666666", "grid": "#e6e6e6", "bar": "#257de0"}
PANELS = [
    ("odd numbers", "Cuántos impares trae la combinación", ["0", "1", "2", "3", "4", "5"],
     lambda c: "con %s impares" % c),
    ("tens-blocks touched", "Cuántas decenas distintas toca", ["1", "2", "3", "4", "5"],
     lambda c: "en %s decenas distintas" % c),
    ("consecutive pairs", "Cuántos pares de números seguidos trae", ["0", "1", "2", "3"],
     lambda c: "sin números seguidos" if c == "0" else "con %s pares de seguidos" % c),
]


def pct(x):
    return ("%.1f" % (100 * x)).replace(".", ",") + " %"


def panel(shape, title, cats, words, left, top, width):
    slot = width / len(cats)
    bar = min(24, slot * 0.42)
    h = 150
    peak = max(max(shape[c]["drawn"], shape[c]["exact"]) for c in cats)
    ymax = 0.1 * (int(peak * 10 + 0.5) + 1)  # headroom for the label above the tallest column
    y = lambda v: top + 40 + h * (1 - v / ymax)
    s = f'<text x="{left}" y="{top + 14}" class="h2">{title}</text>'
    ticks = [t / 10 for t in range(0, int(round(ymax * 10)) + 1, 2 if ymax > 0.45 else 1)]
    for t in ticks:
        s += f'<line x1="{left + 40}" x2="{left + 40 + width}" y1="{y(t)}" y2="{y(t)}" stroke="{C["grid"]}" stroke-width="1"/>'
        s += f'<text x="{left + 32}" y="{y(t) + 4.5}" class="axis" text-anchor="end">{int(round(100 * t))} %</text>'
    for i, c in enumerate(cats):
        cx = left + 40 + i * slot + slot / 2
        d, e = shape[c]["drawn"], shape[c]["exact"]
        x0, r, base = cx - bar / 2, 4, y(0)
        if y(0) - y(d) > 2 * r:
            s += f'<path d="M{x0} {base}V{y(d) + r}q0 {-r} {r} {-r}h{bar - 2 * r}q{r} 0 {r} {r}V{base}z" fill="{C["bar"]}"/>'
        else:
            s += f'<rect x="{x0}" y="{y(d)}" width="{bar}" height="{max(1, base - y(d))}" fill="{C["bar"]}"/>'
        # what chance gives: a short dashed mark across the column
        s += (f'<line x1="{cx - bar / 2 - 7}" x2="{cx + bar / 2 + 7}" y1="{y(e)}" y2="{y(e)}" stroke="{C["text"]}" '
              f'stroke-width="2" stroke-dasharray="4 3"/>')
        s += f'<text x="{cx}" y="{base + 17}" class="axis" text-anchor="middle">{c}</text>'
    # one direct label: the most common shape
    top_cat = max(cats, key=lambda c: shape[c]["exact"])
    i = cats.index(top_cat)
    cx = left + 40 + i * slot + slot / 2
    yy = min(y(shape[top_cat]["drawn"]), y(shape[top_cat]["exact"])) - 8
    s += f'<text x="{cx}" y="{yy}" class="value" text-anchor="middle">{pct(shape[top_cat]["drawn"])}</text>'
    note = (f'La forma más común, {words(top_cat)}, salió el {pct(shape[top_cat]["drawn"])} de las veces; '
            f'el azar da {pct(shape[top_cat]["exact"])}.')
    s += f'<text x="{left}" y="{top + 40 + h + 42}" class="note">{note}</text>'
    return s, 40 + h + 56


def main():
    res = json.load(open(sys.argv[1]))
    shapes = res["shapes"]
    n = res["baloto"] + res["revancha"]
    width = 640
    body, top = "", 0
    for key, title, cats, words in PANELS:
        svg, height = panel(shapes[key], title, cats, words, 0, top, 560)
        body += svg
        top += height + 26
    legend = (f'<svg width="{width}" height="26"><rect x="0" y="6" width="14" height="14" rx="3" fill="{C["bar"]}"/>'
              f'<text x="22" y="18" class="axis">Lo que salió en los sorteos</text>'
              f'<line x1="232" x2="262" y1="13" y2="13" stroke="{C["text"]}" stroke-width="2" stroke-dasharray="4 3"/>'
              f'<text x="270" y="18" class="axis">Lo que da el azar (todas las combinaciones posibles)</text></svg>')
    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Baloto: la forma de las combinaciones</title>
<style>
  body {{ margin: 0; background: {C["surface"]}; font-family: system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: {C["text"]}; }}
  .viz-root {{ width: {width}px; padding: 24px 24px 12px; }}
  h1 {{ font-size: 22px; line-height: 1.25; margin: 0 0 6px; font-weight: 650; }}
  p.sub {{ font-size: 15px; line-height: 1.4; margin: 0 0 12px; color: {C["soft"]}; }}
  .h2 {{ font-size: 16px; font-weight: 600; fill: {C["text"]}; }}
  .axis {{ font-size: 13px; fill: {C["soft"]}; }}
  .value {{ font-size: 13px; font-weight: 600; fill: {C["text"]}; stroke: {C["surface"]}; stroke-width: 4px; paint-order: stroke; }}
  .note {{ font-size: 14px; fill: {C["soft"]}; }}
</style></head><body><div class="viz-root">
<h1>Sí hay formas más comunes, y son las del azar</h1>
<p class="sub">Los {n:,} sorteos de Baloto y Revancha, clasificados por su forma. Cada barra es la parte de los sorteos que salió con esa forma.</p>
{legend}
<svg width="{width}" height="{top}" viewBox="0 0 {width} {top}" role="img" aria-label="Formas de las combinaciones: lo que salió contra lo que da el azar">
{body}
</svg></div></body></html>""".replace(f"{n:,}", f"{n:,}".replace(",", "."))
    open(sys.argv[2], "w").write(html)
    print("->", sys.argv[2])


if __name__ == "__main__":
    main()
