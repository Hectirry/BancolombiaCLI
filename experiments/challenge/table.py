"""Markdown table of the lockbox scores in results/ (z positive = better than chance).

  python3 -I table.py [results-dir]
"""
import json, os, sys

d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
ROWS = [("M", "M — mechanism and schedule"), ("T", "T — time and frequency"), ("I", "I — information theory"),
        ("E", "E — automated rule search"), ("N", "N — pretrained models"),
        ("control-hot", "control: most drawn first"), ("control-shuffle", "control: random order"),
        ("planted-hot", "planted bias, most drawn first")]
print("| Submission | Ball in the first two (37.5 expected) | z | Mean rank of the ball (8.5) | z | Five-number matches a draw (0.5814) | z | Mean rank of the numbers (22) | z |")
print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
for key, label in ROWS:
    path = os.path.join(d, key + ".json")
    if not os.path.exists(path):
        continue
    p = json.load(open(path))["pooled"]
    print(f"| {label} | {p['top2']} | {p['top2_z']:+.2f} | {p['brank']:.3f} | {p['brank_z']:+.2f} | {p['top5_per_draw']:.4f} | {p['top5_z']:+.2f} | {p['mrank']:.3f} | {p['mrank_z']:+.2f} |")
print()
print("| Per machine (z) | Baloto: first two | ball rank | five numbers | number rank | Revancha: first two | ball rank | five numbers | number rank |")
print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
for key, label in ROWS[:5]:
    path = os.path.join(d, key + ".json")
    if not os.path.exists(path):
        continue
    r = json.load(open(path))
    cells = [f"{r[g][k]:+.2f}" for g in ("baloto", "revancha") for k in ("top2_z", "brank_z", "top5_z", "mrank_z")]
    print(f"| {label.split(' — ')[0]} | " + " | ".join(cells) + " |")
