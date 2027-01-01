"""
Do tickets, automatic ones included, steer away from the winning numbers?

If the operator's quick pick avoided winning combinations, the country would
have fewer winners in the high tiers than the low tiers imply. Winners of every
tier are published; their ratios under chance need no sales figure.

  python3 -I tiers.py [~/.bancolombia/baloto-draws.json]
"""
import json, math, os, sys
from math import comb

draws = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.bancolombia/baloto-draws.json")))["draws"]
WAYS = {"5+S": 1, "5": 15, "4+S": 190, "4": 2850, "3+S": 10 * comb(38, 2), "3": 150 * comb(38, 2),
        "2+S": 10 * comb(38, 3), "1+S": 5 * comb(38, 4) + comb(38, 5)}
won, n, dates = dict.fromkeys(WAYS, 0), 0, []
for d in draws:
    t = {x["tier"]: x["winners"] for x in d.get("tiers") or []}
    if t.get("1+S"):
        n += 1
        dates.append(d["date"])
        for k in WAYS:
            won[k] += t.get(k, 0)
scale = sum(won.values()) / sum(WAYS.values())
print(f"{n} draws of both machines with winners published, {min(dates)} to {max(dates)}")
for k, w in WAYS.items():
    e = scale * w
    print(f"{k:4s} winners {won[k]:>10d}  chance {e:>12.1f}  ratio {won[k] / e:.3f}  z {(won[k] - e) / math.sqrt(e):+.2f}")
