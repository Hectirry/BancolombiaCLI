"""
A fair history in the format of export.ts: the control for the in-sample fit.

Same length and dates as the real file, every draw replaced by five numbers
from 1..43 and a ball from 1..16 drawn uniformly (seeded, so it reproduces).
Whatever the genetic algorithm "learns" on this file is what it learns from
nothing.

  python -I fair.py <draws.json> <fair.json> [seed=1]
"""

import json
import random
import sys


def main():
    real = json.load(open(sys.argv[1]))
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    fair = {
        game: [{"date": d["date"], "main": sorted(rng.sample(range(1, 44), 5)), "super": rng.randint(1, 16)}
               for d in draws]
        for game, draws in real.items()
    }
    json.dump(fair, open(sys.argv[2], "w"))
    print(f"{sum(len(v) for v in fair.values())} fair draws -> {sys.argv[2]}")


main()
