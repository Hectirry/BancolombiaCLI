#!/usr/bin/env python3
"""
Table 1 of Genest, Lockhart & Stephens, "χ² and the lottery" (The Statistician
51, 2002, 243–257), for Baloto and Revancha.

The paper tests whether every subset of c numbers comes out equally often:
Pearson's X² over all C(N, c) subsets, whose limiting law — because the
numbers leave the machine without replacement — is not a χ² but a weighted
sum of c independent χ² variables (their formulas 9 and 10), approximated by
a + b·χ²(ν) matching three moments (their Section 4). They applied it to the
first 1 798 draws of Canada's Lotto 6/49.

  python3 -I genest.py <sorteos.csv> [--sims 5000] [--seed 2002] [--out file.json]

<sorteos.csv> comes from `bun experiments/naive/export.ts`. Needs numpy and scipy.

The program first checks itself against the paper: the weights 215/47 and
903/1081, the mean 1 161 and the variance 3 581.69 for pairs in 6/49, and the
p-values of its Table 1 from the X² values printed there.

For each machine and c = 1 … 4 it prints the expected count per subset, X²,
the paper's upper-tail p (lack of uniformity), and — because these machines
have leaned to the even side — the share of fair histories of the same length
with an X² as low, by simulation.

Written before the run on the real draws. Expected: no cell with an
upper-tail p below 0.05. c = 1 on the even side on both machines (the watch
item: 2.1 % and 9.5 % of fair machines as even); c = 2 low on Baloto and
ordinary on Revancha (800.95 and 880.78 against 893 on the 2018–2026
history); c = 3 and c = 4 ordinary.
"""
import argparse
import csv
import json
import sys
from itertools import combinations
from math import comb

import numpy as np
from scipy.stats import chi2


def law(N, k, c):
    """Weights and degrees of freedom of the limiting law (formulas 9 and 10), and its three-moment fit."""
    w = [comb(k - l, k - c) * comb(N - c - l, k - c) / comb(N - c, k - c) for l in range(1, c + 1)]
    nu = [comb(N, l) - comb(N, l - 1) for l in range(1, c + 1)]
    m1 = sum(a * b for a, b in zip(w, nu))
    m2 = sum(a * a * b for a, b in zip(w, nu))
    m3 = sum(a ** 3 * b for a, b in zip(w, nu))
    b = m3 / m2
    df = m2 ** 3 / m3 ** 2
    a = m1 - b * df
    return {"w": w, "nu": nu, "mean": m1, "var": 2 * m2, "a": a, "b": b, "df": df}


def upper_p(x2, N, k, c):
    f = law(N, k, c)
    return float(chi2.sf((x2 - f["a"]) / f["b"], f["df"]))


def self_check():
    f = law(49, 6, 2)
    assert abs(f["w"][0] - 215 / 47) < 1e-12 and abs(f["w"][1] - 903 / 1081) < 1e-12, f["w"]
    assert f["nu"] == [48, 1127] and abs(f["mean"] - 1161) < 1e-9 and abs(f["var"] - 3581.69) < 0.01, f
    table1 = {1: (54.34, 0.104), 2: (1190.95, 0.300), 3: (18416.4, 0.476), 4: (211899.2, 0.479)}
    out = {}
    for c, (x2, p) in table1.items():
        mine = upper_p(x2, 49, 6, c)
        assert abs(mine - p) < 0.0015, (c, mine, p)
        out[c] = mine
    assert abs(upper_p(57.64, 49, 7, 1) - 0.044) < 0.0015
    return out


def statistic(nums, N, c):
    """Pearson's X² over all subsets of size c: Σ O² / e − n·C(k, c)."""
    n, k = nums.shape
    m = nums - 1
    total = 0
    counts = np.zeros(N ** c, dtype=np.int64)
    for cols in combinations(range(k), c):
        key = np.zeros(n, dtype=np.int64)
        for j in cols:
            key = key * N + m[:, j]
        counts += np.bincount(key, minlength=N ** c)
    total = float((counts.astype(np.float64) ** 2).sum())
    e = n * comb(N - c, k - c) / comb(N, k)
    return total / e - n * comb(k, c), e


def fair(rng, n, N, k):
    return np.sort(np.argsort(rng.random((n, N)), axis=1)[:, :k] + 1, axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--sims", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=2002)
    ap.add_argument("--out")
    a = ap.parse_args()

    checked = self_check()
    print("Self-check against the paper (6/49): weights, mean 1 161, variance 3 581.69, and Table 1's p-values "
          + ", ".join(f"c={c}: {p:.3f}" for c, p in checked.items()) + " — reproduced.")

    N, K = 43, 5
    rows = list(csv.DictReader(open(a.csv, newline="")))
    rng = np.random.default_rng(a.seed)
    result = {"paper": "Genest, Lockhart & Stephens (2002)", "sims": a.sims, "seed": a.seed, "machines": {}}
    for game in ("baloto", "revancha"):
        r = sorted((x for x in rows if x["juego"] == game), key=lambda x: x["fecha"])
        nums = np.array([[int(x["n%d" % i]) for i in range(1, 6)] for x in r], dtype=np.int64)
        nums.sort(axis=1)
        n = len(nums)
        sims = {c: np.empty(a.sims) for c in (1, 2, 3, 4)}
        for s in range(a.sims):
            h = fair(rng, n, N, K)
            for c in sims:
                sims[c][s] = statistic(h, N, c)[0]
        print(f"\n{game}: {n} draws, {r[0]['fecha']} to {r[-1]['fecha']}; {a.sims} fair histories")
        print(f"  {'c':>1s} {'subsets':>8s} {'expected each':>14s} {'X²':>12s} {'limit mean':>11s} {'p (paper, upper)':>17s} "
              f"{'fair as high':>13s} {'fair as low':>12s}")
        cells = []
        for c in (1, 2, 3, 4):
            x2, e = statistic(nums, N, c)
            f = law(N, K, c)
            p = upper_p(x2, N, K, c)
            hi = float((np.sum(sims[c] >= x2) + 1) / (a.sims + 1))
            lo = float((np.sum(sims[c] <= x2) + 1) / (a.sims + 1))
            print(f"  {c:1d} {comb(N, c):8d} {e:14.4f} {x2:12.2f} {f['mean']:11.1f} {p:17.3f} {100 * hi:12.1f}% {100 * lo:11.1f}%")
            cells.append({"c": c, "subsets": comb(N, c), "expectedEach": e, "x2": x2, "limitMean": f["mean"],
                          "limitVar": f["var"], "pUpperPaper": p, "fairAsHigh": hi, "fairAsLow": lo,
                          "fairMean": float(sims[c].mean()), "fairSd": float(sims[c].std())})
        result["machines"][game] = {"draws": n, "from": r[0]["fecha"], "to": r[-1]["fecha"], "cells": cells}
    if a.out:
        json.dump(result, open(a.out, "w"), indent=1)
        print(f"\n-> {a.out}")


if __name__ == "__main__":
    sys.exit(main())
