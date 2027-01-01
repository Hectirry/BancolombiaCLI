#!/usr/bin/env python3
"""
Patterns in the combinations that did come out.

The other half of Wald's question (`experiments/wald/` looked at what never
came out): read the draws themselves for structure in their groups, with the
statistical models built for finding it. Every figure is compared with fair
machines drawing on the same dates, so nothing here leans on an asymptotic
formula.

  python3 -I patterns.py <sorteos.csv> [--sims 5000] [--em-sims 1000] [--seed 7]
                         [--fair SEED | --planted SEED [--weight 2.0]] [--power] [--out results.json]

<sorteos.csv> comes from `bun experiments/naive/export.ts`.

The models, and what each would catch:

 shapes     the familiar templates of a combination (odd numbers, low numbers,
            tens-blocks touched, consecutive pairs, final digits, sum band):
            exact law from all 962 598 quintets against what was drawn.
 typical    the "probable combinations" idea: the typical-shaped quintets as
            a class — how often the draws fall in it, and how many numbers
            the tickets of that class match.
 spectrum   principal components of the draw x number matrix: a group of
            numbers that travel together (or avoid each other) shows as an
            eigenvalue outside the fair range, whatever the group is.
 mining     association mining with its multiple comparisons priced in: the
            most and least drawn pair, the most drawn triple, triples drawn
            four times or more.
 distance   the 42 distances between two numbers of a draw: neighbours in a
            loading rack, or any "same remainder" habit.
 carry      what a draw shares with the one before, the one two before, the
            other machine the same night and the night before — the numbers
            themselves and their neighbours.
 twins      draws that resemble each other: pairs of draws sharing three and
            four numbers.
 classes    a latent-class model (two hidden kinds of draw, fitted by EM):
            several ball sets with different habits would show as a gain in
            likelihood over one kind.

`--fair` and `--planted` replace the real numbers on the real dates: a fair
machine, or one with a planted club (six numbers that like to come out
together). `--power` says how large a club the battery can see.
"""
import argparse
import csv
import itertools
import json
import sys
from multiprocessing import Pool

import numpy as np

N, K = 43, 5
CLUB = np.array([3, 11, 19, 27, 35, 41])
TRI = list(itertools.combinations(range(K), 3))
PAIRS = list(itertools.combinations(range(K), 2))


# ── data ────────────────────────────────────────────────────────────────────

def load(path):
    rows = list(csv.DictReader(open(path, newline="")))
    out = {}
    for g in ("baloto", "revancha"):
        r = sorted((x for x in rows if x["juego"] == g), key=lambda x: x["fecha"])
        nums = np.array([[int(x["n%d" % i]) for i in range(1, 6)] for x in r], dtype=np.int64)
        nums.sort(axis=1)
        out[g] = {"dates": [x["fecha"] for x in r], "nums": nums}
    return out


def structure(data):
    """Index pairs that depend on the calendar only: same night, previous night across machines."""
    db, dr = data["baloto"]["dates"], data["revancha"]["dates"]
    ib = {d: i for i, d in enumerate(db)}
    ir = {d: i for i, d in enumerate(dr)}
    nights = sorted(set(db) | set(dr))
    prev = {d: nights[i - 1] for i, d in enumerate(nights) if i > 0}
    same = [(ib[d], ir[d]) for d in nights if d in ib and d in ir]
    b_after_r = [(ib[d], ir[prev[d]]) for d in db if d in prev and prev[d] in ir]
    r_after_b = [(ir[d], ib[prev[d]]) for d in dr if d in prev and prev[d] in ib]
    return {"nB": len(db), "nR": len(dr), "same": np.array(same), "b_after_r": np.array(b_after_r),
            "r_after_b": np.array(r_after_b)}


def fair_nums(rng, n):
    return np.sort(np.argsort(rng.random((n, N)), axis=1)[:, :K] + 1, axis=1)


def planted_nums(rng, n, weight):
    """A club: draws with fewer than two of its six numbers are drawn again with probability 1 - 1/weight."""
    out = np.empty((0, K), dtype=np.int64)
    while len(out) < n:
        cand = fair_nums(rng, 2 * n)
        members = np.isin(cand, CLUB).sum(axis=1)
        keep = (members >= 2) | (rng.random(len(cand)) < 1.0 / weight)
        out = np.vstack([out, cand[keep]])
    return out[:n]


def indicator(nums):
    x = np.zeros((len(nums), N), dtype=np.float64)
    x[np.arange(len(nums))[:, None], nums - 1] = 1.0
    return x


# ── exact tables from every quintet ─────────────────────────────────────────

def features(nums):
    s = nums.sum(axis=1)
    return {
        "odd": (nums % 2).sum(axis=1),
        "low": (nums <= 21).sum(axis=1),
        "decades": _distinct(nums // 10),
        "consecutive": (np.diff(nums, axis=1) == 1).sum(axis=1),
        "digits": _distinct(nums % 10),
        "sum": s,
    }


def _distinct(a):
    a = np.sort(a, axis=1)
    return 1 + (np.diff(a, axis=1) != 0).sum(axis=1)


def exact_tables():
    q = np.array(list(itertools.combinations(range(1, N + 1), K)), dtype=np.int64)
    f = features(q)
    edges = np.quantile(f["sum"], [0.2, 0.4, 0.6, 0.8])
    f["sum"] = np.searchsorted(edges, f["sum"], side="right")
    tables = {}
    for name, v in f.items():
        c = np.bincount(v, minlength=6)
        tables[name] = c / c.sum()
    typical = (np.isin(f["odd"], (2, 3)) & np.isin(f["low"], (2, 3)) & (f["decades"] >= 3)
               & (f["consecutive"] <= 1) & np.isin(f["sum"], (1, 2, 3)))
    weight = np.bincount(q[typical].ravel(), minlength=N + 1)[1:] / typical.sum()
    return {"edges": edges, "tables": tables, "typical_share": typical.mean(), "typical_weight": weight}


def typical_mask(f):
    return (np.isin(f["odd"], (2, 3)) & np.isin(f["low"], (2, 3)) & (f["decades"] >= 3)
            & (f["consecutive"] <= 1) & np.isin(f["sum"], (1, 2, 3)))


# ── the statistics ──────────────────────────────────────────────────────────

def chi2(obs, p, n):
    e = n * p
    big = e >= 5
    stat = ((obs[big] - e[big]) ** 2 / e[big]).sum()
    if (~big).any() and e[~big].sum() > 0:
        stat += (obs[~big].sum() - e[~big].sum()) ** 2 / e[~big].sum()
    return stat


def shifted(x):
    near = np.zeros_like(x)
    near[:, 1:] = x[:, :-1]
    near[:, :-1] = np.maximum(near[:, :-1], x[:, 1:])
    return near


def carry(xa, xb):
    """Numbers of the rows of xa found in the matching rows of xb, and next to one of them."""
    return (xa * xb).sum(), (xa * shifted(xb)).sum(), len(xa)


def battery(nb, nr, st, ex):
    out = {}
    both = np.vstack([nb, nr])
    n = len(both)
    xb, xr = indicator(nb), indicator(nr)
    x = np.vstack([xb, xr])

    # shapes
    f = features(both)
    f["sum"] = np.searchsorted(ex["edges"], f["sum"], side="right")
    for name, p in ex["tables"].items():
        out["shapes/" + name] = chi2(np.bincount(f[name], minlength=6).astype(float), p, n)

    # typical class
    out["typical/share of draws"] = typical_mask(f).mean()
    out["typical/matches of its tickets"] = (x @ ex["typical_weight"]).mean()

    # spectrum
    for name, m in (("baloto", xb), ("revancha", xr), ("both", x)):
        ev = np.linalg.eigvalsh(np.corrcoef(m.T))
        out["spectrum/largest, " + name] = ev[-1]
        out["spectrum/smallest, " + name] = ev[1]  # ev[0] is the zero of "five numbers a draw"

    # mining
    pair = (x.T @ x)[np.triu_indices(N, 1)]
    out["mining/most drawn pair"] = pair.max()
    out["mining/least drawn pair"] = pair.min()
    m = both - 1
    tri = np.concatenate([(m[:, a] * N + m[:, b]) * N + m[:, c] for a, b, c in TRI])
    tc = np.bincount(tri, minlength=N ** 3)
    out["mining/most drawn triple"] = tc.max()
    out["mining/triples drawn 4+ times"] = (tc >= 4).sum()

    # distance
    d = np.concatenate([both[:, b] - both[:, a] for a, b in PAIRS])
    obs = np.bincount(d, minlength=N)[1:N].astype(float)
    e = n * 10 * (N - np.arange(1, N)) / 903.0
    z = (obs - e) / np.sqrt(e)
    out["distance/all 42 distances"] = (z ** 2).sum()
    out["distance/largest single one"] = np.abs(z).max()

    # carry-over, both machines pooled
    cells = {
        "previous draw": [carry(xb[1:], xb[:-1]), carry(xr[1:], xr[:-1])],
        "two draws before": [carry(xb[2:], xb[:-2]), carry(xr[2:], xr[:-2])],
        "other machine, same night": [carry(xb[st["same"][:, 0]], xr[st["same"][:, 1]])],
        "other machine, night before": [carry(xb[st["b_after_r"][:, 0]], xr[st["b_after_r"][:, 1]]),
                                        carry(xr[st["r_after_b"][:, 0]], xb[st["r_after_b"][:, 1]])],
    }
    for name, parts in cells.items():
        same = sum(p[0] for p in parts)
        near = sum(p[1] for p in parts)
        k = sum(p[2] for p in parts)
        out["carry/" + name + ", same numbers"] = same / k
        out["carry/" + name + ", neighbours"] = near / k

    # twins
    g = np.rint(x @ x.T).astype(np.int64)[np.triu_indices(n, 1)]
    sh = np.bincount(g, minlength=6)
    out["twins/pairs of draws sharing 3"] = sh[3]
    out["twins/pairs of draws sharing 4"] = sh[4]
    return out


def em_gain(x, restarts=2, iters=30):
    """Log-likelihood gained by two hidden kinds of draw over one (mixture of multinomials, EM)."""
    n = len(x)
    q1 = (x.sum(axis=0) + 0.5) / (x.sum() + 0.5 * N)
    ll1 = (x @ np.log(q1)).sum()
    best = -np.inf
    for r in range(restarts):
        resp = np.random.default_rng(1000 + r).dirichlet([1.0, 1.0], size=n)
        ll = -np.inf
        for _ in range(iters):
            pi = resp.mean(axis=0)
            q = resp.T @ x + 0.5
            q /= q.sum(axis=1, keepdims=True)
            lg = x @ np.log(q).T + np.log(pi)
            top = lg.max(axis=1, keepdims=True)
            ll = (top[:, 0] + np.log(np.exp(lg - top).sum(axis=1))).sum()
            resp = np.exp(lg - top)
            resp /= resp.sum(axis=1, keepdims=True)
        best = max(best, ll)
    return best - ll1


def classes(nb, nr):
    xb, xr = indicator(nb), indicator(nr)
    return {"classes/two kinds of draw, baloto": em_gain(xb),
            "classes/two kinds of draw, revancha": em_gain(xr),
            "classes/two kinds of draw, both": em_gain(np.vstack([xb, xr]))}


# ── Monte Carlo ─────────────────────────────────────────────────────────────

_G = {}


def _init(st, ex):
    _G["st"], _G["ex"] = st, ex


def _sim(seed):
    rng = np.random.default_rng(seed)
    return battery(fair_nums(rng, _G["st"]["nB"]), fair_nums(rng, _G["st"]["nR"]), _G["st"], _G["ex"])


def _sim_em(seed):
    rng = np.random.default_rng(seed)
    return classes(fair_nums(rng, _G["st"]["nB"]), fair_nums(rng, _G["st"]["nR"]))


def null(st, ex, sims, em_sims, seed):
    with Pool(4, initializer=_init, initargs=(st, ex)) as pool:
        a = pool.map(_sim, [seed * 1_000_003 + i for i in range(sims)], chunksize=25)
        b = pool.map(_sim_em, [seed * 2_000_003 + i for i in range(em_sims)], chunksize=10)
    dist = {k: np.array([r[k] for r in a]) for k in a[0]}
    dist.update({k: np.array([r[k] for r in b]) for k in b[0]})
    return dist


def verdict(real, dist):
    rows = []
    for name, v in real.items():
        d = dist[name]
        lo = (np.sum(d <= v) + 1) / (len(d) + 1)
        hi = (np.sum(d >= v) + 1) / (len(d) + 1)
        one_sided = name.startswith("classes/")
        p = hi if one_sided else min(1.0, 2 * min(lo, hi))
        rows.append({"cell": name, "real": float(v), "fair": float(d.mean()), "sd": float(d.std()),
                     "z": float((v - d.mean()) / d.std()) if d.std() > 0 else 0.0, "p": float(p)})
    return rows


def show(rows, threshold):
    print(f"{'cell':52s} {'real':>10s} {'fair machine':>20s} {'z':>6s} {'p':>7s}")
    group = ""
    for r in rows:
        g = r["cell"].split("/")[0]
        if g != group:
            group = g
            print()
        flag = "  <-- clears" if r["p"] < threshold else ""
        print(f"{r['cell']:52s} {r['real']:10.4f} {r['fair']:11.4f} ± {r['sd']:<7.4f} {r['z']:+6.2f} {r['p']:7.4f}{flag}")
    print(f"\n{len(rows)} cells; Bonferroni threshold p < {threshold:.5f}; smallest p {min(r['p'] for r in rows):.4f}; "
          f"cells below 0.05: {sum(r['p'] < 0.05 for r in rows)} (a fair machine gives about {0.05 * len(rows):.1f})")


def shapes_table(nums, ex):
    f = features(nums)
    f["sum"] = np.searchsorted(ex["edges"], f["sum"], side="right")
    names = {"odd": "odd numbers", "low": "numbers up to 21", "decades": "tens-blocks touched",
             "consecutive": "consecutive pairs", "digits": "different final digits", "sum": "sum band (fifths)"}
    out = {}
    print("\nShapes: share of the draws against the exact share of all quintets")
    for key, label in names.items():
        obs = np.bincount(f[key], minlength=6) / len(nums)
        line = []
        out[label] = {}
        for v in range(6):
            if ex["tables"][key][v] > 0:
                line.append(f"{v}: {100 * obs[v]:.1f} % ({100 * ex['tables'][key][v]:.1f} %)")
                out[label][str(v)] = {"drawn": float(obs[v]), "exact": float(ex["tables"][key][v])}
        print(f"  {label:24s} " + "   ".join(line))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--sims", type=int, default=5000)
    ap.add_argument("--em-sims", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--fair", type=int)
    ap.add_argument("--planted", type=int)
    ap.add_argument("--weight", type=float, default=2.0)
    ap.add_argument("--power", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()

    data = load(a.csv)
    st = structure(data)
    ex = exact_tables()
    nb, nr = data["baloto"]["nums"], data["revancha"]["nums"]
    label = "real draws"
    if a.fair is not None:
        rng = np.random.default_rng(a.fair)
        nb, nr = fair_nums(rng, st["nB"]), fair_nums(rng, st["nR"])
        label = f"FAIR MACHINE, seed {a.fair}"
    if a.planted is not None:
        rng = np.random.default_rng(a.planted)
        nb, nr = planted_nums(rng, st["nB"], a.weight), planted_nums(rng, st["nR"], a.weight)
        label = f"PLANTED CLUB {CLUB.tolist()}, weight {a.weight}, seed {a.planted}"
    print(f"Patterns in the combinations — {label}")
    print(f"Baloto {st['nB']} draws, Revancha {st['nR']}, {len(st['same'])} nights with both; "
          f"{a.sims} fair histories ({a.em_sims} for the latent classes), seed {a.seed}")
    print(f"Typical-shaped quintets: {100 * ex['typical_share']:.1f} % of the 962 598")

    dist = null(st, ex, a.sims, a.em_sims, a.seed)
    real = battery(nb, nr, st, ex)
    real.update(classes(nb, nr))
    rows = verdict(real, dist)
    threshold = 0.05 / len(rows)
    print()
    show(rows, threshold)
    table = shapes_table(np.vstack([nb, nr]), ex)

    power = None
    if a.power:
        print("\nPower: planted clubs against the same fair histories (20 machines each)")
        power = []
        for w in (1.25, 1.5, 2.0):
            found = 0
            which = {}
            for s in range(20):
                rng = np.random.default_rng(50_000 + s)
                pb, pr = planted_nums(rng, st["nB"], w), planted_nums(rng, st["nR"], w)
                r = battery(pb, pr, st, ex)
                r.update(classes(pb, pr))
                hits = [x["cell"] for x in verdict(r, dist) if x["p"] < threshold]
                found += bool(hits)
                for h in hits:
                    which[h.split("/")[0]] = which.get(h.split("/")[0], 0) + 1
            print(f"  weight {w}: found in {found} of 20; by model: {which}")
            power.append({"weight": w, "found": found, "of": 20, "byModel": which})

    if a.out:
        json.dump({"data": label, "baloto": st["nB"], "revancha": st["nR"], "sims": a.sims, "emSims": a.em_sims,
                   "seed": a.seed, "threshold": threshold, "typicalShare": float(ex["typical_share"]),
                   "cells": rows, "shapes": table, "power": power}, open(a.out, "w"), indent=1)
        print(f"\n-> {a.out}")


if __name__ == "__main__":
    sys.exit(main())
