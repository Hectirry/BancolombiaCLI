"""The real history scored with exactly the rule subset used for the fair baseline (Stage 0 + first 3000 of Stage A)."""
import json, numpy as np, lib, analysis
data, dates = lib.load('../design.json'); cal = lib.calendar(dates)
nraw = {"balls": 41, "mains": 43}
W = {t: lib.make_rules(nraw[t], nraw[t] + lib.N_DERIVED, 10000)[:, :2 * (nraw[t] + lib.N_DERIVED) + 3000] for t in nraw}
out = analysis.run_history(data, cal, W, do_es=True, es_seed=3)
json.dump(out, open('results/real_subset.json', 'w'), indent=1)
print('done')
