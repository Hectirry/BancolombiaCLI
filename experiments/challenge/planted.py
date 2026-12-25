"""
A history with a planted bias, to show what the scorer sees when there is something to see:
fair draws, except that ball 7 comes out with probability 0.15 instead of 0.0625 and number 13 is
twice as likely as any other number, on both machines.

  python3 -I planted.py <all.json> <planted.json> [seed=1]
"""
import json, random, sys
real = json.load(open(sys.argv[1]))
rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
def draw():
    # ball 7 at 15 %, the other fifteen share the rest equally
    ball = 7 if rng.random() < 0.15 else rng.choice([b for b in range(1, 17) if b != 7])
    pool = list(range(1, 44))
    weights = [2.0 if n == 13 else 1.0 for n in pool]
    main = []
    for _ in range(5):
        n = rng.choices(pool, weights)[0]
        i = pool.index(n); pool.pop(i); weights.pop(i)
        main.append(n)
    return sorted(main), ball
out = {}
for g, draws in real.items():
    out[g] = []
    for d in draws:
        main, ball = draw()
        out[g].append({"date": d["date"], "main": main, "super": ball})
json.dump(out, open(sys.argv[2], "w"))
print("planted history ->", sys.argv[2])
