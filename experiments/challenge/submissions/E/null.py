"""Fair-machine baseline: the same rules, the same dates, simulated fair pairs of machines.
usage: null.py <seed0> <n_sims> <n_random_rules> <out.json> [planted_lift]"""
import json, os, sys, time
import numpy as np
import lib, analysis

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    seed0, n, n_random, outp = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    lift = float(sys.argv[5]) if len(sys.argv) > 5 else None
    _, dates = lib.load(os.path.join(HERE, "..", "design.json"))   # dates only
    cal = lib.calendar(dates)
    nraw = {"balls": 41, "mains": 43}
    # the first rules of the real search: all of Stage 0 and the first n_random of Stage A
    W = {t: lib.make_rules(nraw[t], nraw[t] + lib.N_DERIVED, 10000)[:, :2 * (nraw[t] + lib.N_DERIVED) + n_random]
         for t in nraw}
    res = []
    t0 = time.time()
    for s in range(n):
        rng = np.random.default_rng(1_000_000 + seed0 + s)
        data = analysis.fair_history(rng) if lift is None else analysis.planted_history(rng, lift=lift)
        res.append(analysis.run_history(data, cal, W, do_es=True, es_seed=3))
        if s == 0 or (s + 1) % 10 == 0:
            print(s + 1, round(time.time() - t0, 1), flush=True)
            json.dump(res, open(outp, "w"))
    json.dump(res, open(outp, "w"))
