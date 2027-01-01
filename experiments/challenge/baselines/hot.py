"""Control: the all-time count on each machine, most drawn first (ties to the lower number)."""
import json, sys
h = json.load(open(sys.argv[1]))
out = {}
for g in ("baloto", "revancha"):
    balls = [0] * 17
    mains = [0] * 44
    for d in h[g]:
        balls[d["super"]] += 1
        for n in d["main"]:
            mains[n] += 1
    out[g] = {"balls": sorted(range(1, 17), key=lambda b: (-balls[b], b)),
              "mains": sorted(range(1, 44), key=lambda n: (-mains[n], n))}
print(json.dumps(out))
