"""Dev table for every candidate, the pre-registered selection, and (with --confirm) the one look at 701-859.
usage: choose.py [--confirm]"""
import os, sys, pickle, math
import numpy as np
from common import load, MACHINES, evaluate, fmt, shrink_logloss, ranks_of

HERE = os.path.dirname(os.path.abspath(__file__))
data = load()
FILES = {
    "1 chronos-tiny/ind": "scores_chronos_tiny_ind.pkl",
    "2 chronos-tiny/roll": "scores_chronos_tiny_roll.pkl",
    "3 chronos-small/ind": "scores_chronos_small_ind.pkl",
    "4 chronos-small/roll": "scores_chronos_small_roll.pkl",
    "5 tabpfn-v2/lag8": "scores_tabpfn.pkl",
    "6 distilgpt2/in-context": "scores_lm_400_859.pkl",
}
C = {}
for name, f in FILES.items():
    p = os.path.join(HERE, f)
    if os.path.exists(p):
        C[name] = pickle.load(open(p, "rb"))
    else:
        print("missing", name)

# 7: rank-average ensemble (higher = better): score = -(mean rank)
if len(C) >= 2:
    SB = {m: {} for m in MACHINES}
    SM = {m: {} for m in MACHINES}
    for mi, m in enumerate(MACHINES):
        for i in range(400, 859):
            SB[m][i] = -np.mean([ranks_of(c[0][m][i], i * 2 + mi) for c in C.values()], axis=0)
            SM[m][i] = -np.mean([ranks_of(c[1][m][i], i * 2 + mi + 7) for c in C.values()], axis=0)
    C[f"7 rank-average of {len(C)}"] = (SB, SM)

DEV, CONF = range(400, 700), range(700, 859)
print("=== DEV 401-700, pooled over both machines (600 machine-nights) ===")
best_b = best_m = None
for name, (SB, SM) in C.items():
    r = evaluate(SB, SM, data, DEV)
    p = r["pooled"]
    zb, zm = p["top2_z"] + p["brank_z"], p["top5_z"] + p["mrank_z"]
    print(f"{name:26s} {fmt(p)}")
    print(f"{'':26s}   balls z-sum {zb:+.2f}   mains z-sum {zm:+.2f}   | per machine: "
          + "; ".join(f"{m}: top2 z {r[m]['top2_z']:+.2f}, rank z {r[m]['brank_z']:+.2f}, top5 z {r[m]['top5_z']:+.2f}, mrank z {r[m]['mrank_z']:+.2f}" for m in MACHINES))
    if not name.startswith("7"):
        sh = shrink_logloss(SB, SM, data, DEV)
        bb = min(sh, key=lambda k: sh[k][0]); bm = min(sh, key=lambda k: sh[k][1])
        print(f"{'':26s}   best mixing weight on the model: balls lam={bb} (LL {sh[bb][0]:.4f} vs {math.log(16):.4f}), mains lam={bm} (LL {sh[bm][1]:.4f} vs {math.log(43):.4f})")
    if best_b is None or zb > best_b[1]:
        best_b = (name, zb)
    if best_m is None or zm > best_m[1]:
        best_m = (name, zm)
print(f"\nSELECTED balls: {best_b[0]} (dev z-sum {best_b[1]:+.2f});  mains: {best_m[0]} (dev z-sum {best_m[1]:+.2f})")

if "--confirm" in sys.argv:
    print("\n=== CONFIRM 701-859 (looked at once, chosen pair only) ===")
    SB = C[best_b[0]][0]
    SM = C[best_m[0]][1]
    r = evaluate(SB, SM, data, CONF)
    for k in ("pooled",) + MACHINES:
        print(f"{k:9s} {fmt(r[k])}")
