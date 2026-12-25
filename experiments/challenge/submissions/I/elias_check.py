"""Direction of the runs/monobit statistics on the Elias-coded mains streams, and a
fair-machine-through-the-encoder check that the runs p-value is uniform (so the encoding,
not just the bit model, is validated)."""
import math, sys, json
import numpy as np
from math import comb
from common import load
NCOMB = comb(43, 5)
BLOCKS = []; start = 0
for k in range(NCOMB.bit_length() - 1, -1, -1):
    if NCOMB >> k & 1:
        BLOCKS.append((start, k)); start += 1 << k
def elias_bits(mains):
    bits = []
    for c in mains:
        r = sum(comb(int(v), i + 1) for i, v in enumerate(c))
        for st, k in reversed(BLOCKS):
            if r >= st:
                off = r - st
                bits.extend((off >> i) & 1 for i in range(k - 1, -1, -1)); break
    return np.array(bits, dtype=np.int8)
def runs_z(bits):
    nb = len(bits); p1 = bits.mean(); V = 1 + np.count_nonzero(bits[1:] != bits[:-1])
    return (V - 2 * nb * p1 * (1 - p1)) / (2 * math.sqrt(nb) * p1 * (1 - p1)), (2 * bits.sum() - nb) / math.sqrt(nb)
data = load(sys.argv[1])
out = {}
for m in ("baloto", "revancha"):
    b = elias_bits(data[m]["mains"]); zr, zm = runs_z(b)
    out[m] = {"bits": len(b), "share_of_ones": round(float(b.mean()), 4), "z_monobit": round(float(zm), 2), "z_runs": round(float(zr), 2)}
rng = np.random.default_rng(5)
zs = np.array([runs_z(elias_bits(np.sort(np.argsort(rng.random((859, 43)), axis=1)[:, :5], axis=1))) for _ in range(400)])
out["fair_machine_through_encoder"] = {"n": 400, "runs_z_mean": round(float(zs[:, 0].mean()), 3), "runs_z_sd": round(float(zs[:, 0].std()), 3),
                                       "monobit_z_mean": round(float(zs[:, 1].mean()), 3), "monobit_z_sd": round(float(zs[:, 1].std()), 3),
                                       "share_|runs_z|>1.96": round(float((abs(zs[:, 0]) > 1.96).mean()), 3)}
zb, zr = out["baloto"]["z_runs"], out["revancha"]["z_runs"]
from scipy.stats import norm
out["stouffer_runs_both_machines"] = {"z": round((zb + zr) / math.sqrt(2), 2), "p_two_sided": round(float(2 * norm.sf(abs(zb + zr) / math.sqrt(2))), 4)}
json.dump(out, open("results_elias_check.json", "w"), indent=1)
print(json.dumps(out, indent=1))
