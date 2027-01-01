"""Power checks on planted signals: the scans and the predictors must see what a fair machine lacks.

Thresholds are the fair-machine 95 % points of results/pvals.json (1 000 fair histories)."""
import json

import numpy as np

from common import fair_history, load
from model import ar_scores, lhp_scores, tilt_scores
from scan import calendar, cwt_scan, series_matrix, stft_scan, summary_matrix, summary_scan

DESIGN = "/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json"
hist0, dates = load(DESIGN)
n = len(dates)
pv = json.load(open("results/pvals.json"))
rng = np.random.default_rng(7)
t = np.arange(n)


def plant_cycle(depth):
    """Baloto ball 5 on a period-7 cycle during the last 200 draws only: on 3 of every 7 draws
    it is forced with probability `depth` (so it comes out with ~depth + 6 % there, 6 % elsewhere)."""
    h = fair_history(n, rng)
    mains, sup = h["baloto"]
    sup = sup.copy()
    p = np.where(t >= n - 200, depth * (np.cos(2 * np.pi * t / 7) > 0.6), 0.0)
    sup[rng.random(n) < p] = 5
    h["baloto"] = (mains, sup)
    return h


for depth in (0.15, 0.25, 0.35):
    det_s = det_c = 0
    hits = tot = 0
    R = 20
    for r in range(R):
        h = plant_cycle(depth)
        Z, _ = series_matrix(h)
        det_s += stft_scan(Z)[0]["stft/max"] > pv["stft/max"]["mc_95"]
        det_c += cwt_scan(Z)[0]["cwt/max"] > pv["cwt/max"]["mc_95"]
        if r < 8:
            sup = h["baloto"][1]
            for s in range(n - 150, n):
                S = np.zeros((s, 16))
                S[np.arange(s), sup[:s] - 1] = 1
                hits += sup[s] in (np.argsort(-lhp_scores(S, 128, 3), kind="stable")[:2] + 1)
                tot += 1
    z = (hits - tot / 8) / np.sqrt(tot * 7 / 64)
    print(f"local cycle depth {depth:.2f}: detected by STFT max {det_s}/{R}, by wavelet max {det_c}/{R}; "
          f"frozen rule lhp-W128-K3 top-2 {hits}/{tot} = {hits / tot:.3f} (chance 0.125, z {z:+.1f})")

# planted lag-1 persistence in the ball (repeat the previous ball with probability 0.25)
h2 = fair_history(n, rng)
mains, sup = h2["revancha"]
sup = sup.copy()
for s in range(1, n):
    if rng.random() < 0.25:
        sup[s] = sup[s - 1]
h2["revancha"] = (mains, sup)
hits = tot = 0
for s in range(600, n):
    S = np.zeros((s, 16))
    S[np.arange(s), sup[:s] - 1] = 1
    hits += sup[s] in (np.argsort(-ar_scores(S, 1 / 16, 5))[:2] + 1)
    tot += 1
st2 = summary_scan(summary_matrix(h2)[0])[0]
print(f"planted ball persistence 25 %: ar-5 top-2 {hits}/{tot} (chance {tot / 8:.1f}); "
      f"sum/acf-max {st2['sum/acf-max']:.3f} (fair 95 % {pv['sum/acf-max']['mc_95']:.3f}), "
      f"ljung-box-max {st2['sum/ljung-box-max']:.1f} (fair 95 % {pv['sum/ljung-box-max']['mc_95']:.1f})")

# planted sum memory: after a high-sum draw, half the time the next draw comes from 15..43
h3 = fair_history(n, rng)
mains, sup = h3["baloto"]
mains = mains.copy()
for s in range(1, n):
    if mains[s - 1].sum() > 110 and rng.random() < 0.5:
        mains[s] = np.sort(rng.choice(np.arange(15, 44), 5, replace=False))
h3["baloto"] = (mains, sup)
st3, det3 = summary_scan(summary_matrix(h3)[0])
m = tot = 0
for s in range(600, n):
    _, ms = tilt_scores(mains[:s], sup[:s])
    m += len(set((np.argsort(-ms, kind="stable")[:5] + 1).tolist()) & set(mains[s].tolist()))
    tot += 1
print(f"planted sum memory: acf-max {st3['sum/acf-max']:.3f} (series {det3['acf_series']}, lag {det3['acf_lag']}); "
      f"sum-tilt top-5 matches {m / tot:.3f} a draw (chance 0.581)")
