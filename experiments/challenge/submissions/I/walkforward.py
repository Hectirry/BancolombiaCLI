"""Walk-forward record of every expert and of the Bayesian mixture on the design nights.
dev = nights 401-700, confirm = nights 701-859 (1-based).  The pick for night t uses nights
< t only (all experts are online; see common.py).
Usage: python walkforward.py <design.json>
"""
import json
import math
import sys
import time
import numpy as np

from common import (load, ball_experts, bayes_mixture, main_experts, main_mixture,
                    BALL_EXPERTS, MAIN_EXPERTS)

data = load(sys.argv[1])
n = len(data["baloto"]["balls"])
SPLITS = {"dev 401-700": (400, 700), "confirm 701-859": (700, n)}
LN16 = math.log(16)
VAR_RANK_BALL = (16 ** 2 - 1) / 12
VAR_TOP5 = 5 * (5 / 43) * (38 / 43) * (38 / 42)
VAR_MEANRANK = (43 ** 2 - 1) / 12 / 5 * (38 / 42)


def ranks_desc(P):
    """rank (1 = most likely) of every label per row; ties broken by label ascending."""
    order = np.lexsort((np.broadcast_to(np.arange(P.shape[1]), P.shape), -np.round(P, 15)), axis=1)
    r = np.empty_like(order)
    np.put_along_axis(r, order, np.broadcast_to(np.arange(1, P.shape[1] + 1), P.shape), axis=1)
    return r


def ball_metrics(P, y, lo, hi):
    r = ranks_desc(P[lo:hi])[np.arange(hi - lo), y[lo:hi]]
    N = hi - lo
    top2 = int((r <= 2).sum())
    z2 = (top2 - N / 8) / math.sqrt(N * (1 / 8) * (7 / 8))
    zr = (r.mean() - 8.5) / math.sqrt(VAR_RANK_BALL / N)
    ll = -np.log(P[lo:hi][np.arange(N), y[lo:hi]]).mean()
    return {"N": N, "top2": top2, "top2_exp": round(N / 8, 2), "z_top2": round(z2, 2),
            "mean_rank": round(float(r.mean()), 3), "z_rank": round(float(zr), 2),
            "logloss_minus_ln16": round(float(ll - LN16), 4)}


def main_metrics(P, X, lo, hi):
    r = ranks_desc(P[lo:hi])
    N = hi - lo
    drawn = X[lo:hi] == 1
    top5 = int(((r <= 5) & drawn).sum())
    z5 = (top5 - N * 25 / 43) / math.sqrt(N * VAR_TOP5)
    mr = float((r * drawn).sum() / (5 * N))
    zr = (mr - 22) / math.sqrt(VAR_MEANRANK / N)
    p = np.clip(P[lo:hi], 1e-12, 1 - 1e-12)
    ll = -(X[lo:hi] * np.log(p) + (1 - X[lo:hi]) * np.log1p(-p)).sum(axis=1).mean()
    base = -(5 * math.log(5 / 43) + 38 * math.log(38 / 43))
    return {"N": N, "top5_hits": top5, "top5_exp": round(N * 25 / 43, 2), "z_top5": round(z5, 2),
            "mean_rank_drawn": round(mr, 3), "z_rank": round(float(zr), 2),
            "logloss_minus_const": round(float(ll - base), 4)}


out = {"balls": {}, "mains": {}, "weights": {}, "root_weights": {}}
t0 = time.time()
for m, o in (("baloto", "revancha"), ("revancha", "baloto")):
    y = data[m]["balls"]
    P, info = ball_experts(y, data[o]["balls"])
    mix, w = bayes_mixture(P, y, BALL_EXPERTS)
    P["MIXTURE"] = mix
    out["root_weights"][m + ":balls"] = {k: round(v, 4) for k, v in info["root_w"].items()}
    out["weights"][m + ":balls"] = {k: round(float(w[-1, e]), 4) for e, k in enumerate(BALL_EXPERTS)}
    for name in BALL_EXPERTS + ["MIXTURE"]:
        for split, (lo, hi) in SPLITS.items():
            out["balls"][f"{m}|{name}|{split}"] = ball_metrics(P[name], y, lo, hi)
    X = data[m]["X"]
    Pm, info = main_experts(X, data[o]["X"])
    mixm, wm = main_mixture(Pm, X, MAIN_EXPERTS)
    Pm["MIXTURE"] = mixm
    out["root_weights"][m + ":mains"] = {k: round(v, 4) for k, v in info["root_w"].items()}
    out["weights"][m + ":mains"] = {k: round(float(wm[-1, e]), 4) for e, k in enumerate(MAIN_EXPERTS)}
    for name in MAIN_EXPERTS + ["MIXTURE"]:
        for split, (lo, hi) in SPLITS.items():
            out["mains"][f"{m}|{name}|{split}"] = main_metrics(Pm[name], X, lo, hi)
out["seconds"] = round(time.time() - t0, 1)
json.dump(out, open("results_walkforward.json", "w"), indent=1)
print("seconds", out["seconds"])
for sec in ("root_weights", "weights"):
    for k, v in out[sec].items():
        print(sec, k, v)
which = sys.argv[2] if len(sys.argv) > 2 else "dev"
for sec in ("balls", "mains"):
    for k, v in out[sec].items():
        if which in k or which == "all":
            print(k, v)
