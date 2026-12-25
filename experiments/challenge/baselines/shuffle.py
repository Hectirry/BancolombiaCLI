"""Control: a ranking drawn at random, seeded by the number of nights seen."""
import json, random, sys
h = json.load(open(sys.argv[1]))
rng = random.Random(len(h["baloto"]))
out = {}
for g in ("baloto", "revancha"):
    balls = list(range(1, 17)); rng.shuffle(balls)
    mains = list(range(1, 44)); rng.shuffle(mains)
    out[g] = {"balls": balls, "mains": mains}
print(json.dumps(out))
