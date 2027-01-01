"""
Three tests that published audits of real ball-machine lotteries use and the registry lacked.

  pairs   Genest, Lockhart & Stephens (2002, Canada 6/49): the Pearson statistic over the 903 pairs
          of main numbers. A ball that sticks to another would show here and not in single counts.
  order   Coronel-Brizio et al. (2008, Mexico's Melate and Italy's Lotto): the mean vector of the
          SORTED numbers against its exact expectation, mu_i = 44*i/6, as a quadratic form
          Q = n (ybar - mu)' V^-1 (ybar - mu), V the exact covariance of the order statistics.
          It rejected Melate's 6/51 period at p = 0.006.
  eras    homogeneity of the counts before and after two dates fixed in advance from the operator's
          history: 2022-05-25 (a new operator takes over) and 2022-09-28 (a new studio goes on air).

Every statistic is given with the share of fair histories of the same length that reach it, so no
asymptotic law is trusted (balls leave the machine without replacement).

  python -I audit.py <all.json> <out.json> [histories=5000] [seed=1]
"""
import json, sys
from itertools import combinations
import numpy as np

path, out = sys.argv[1], sys.argv[2]
H = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
real = json.load(open(path))
N = len(real["baloto"])
dates = [d["date"] for d in real["baloto"]]
CUTS = {"2022-05-25": sum(d < "2022-05-25" for d in dates), "2022-09-28": sum(d < "2022-09-28" for d in dates)}

# exact mean and covariance of the sorted five of 43, by enumeration
quintets = np.array(list(combinations(range(1, 44), 5)), dtype=float)
MU = quintets.mean(axis=0)
VINV = np.linalg.inv(np.cov(quintets.T, bias=True))


def onehot(mains):                      # (H, n, 5) ints 1..43 -> (H, n, 43) 0/1
    x = np.zeros(mains.shape[:2] + (43,), dtype=np.float32)
    np.put_along_axis(x, mains - 1, 1, axis=2)
    return x


def stats(mains, balls):
    """mains (H, n, 5) sorted ints, balls (H, n) ints. Returns dict of (H,) arrays."""
    Hh, n, _ = mains.shape
    x = onehot(mains)
    res = {}
    # pairs
    co = np.einsum("hni,hnj->hij", x, x)                       # (H, 43, 43) co-occurrence counts
    iu = np.triu_indices(43, 1)
    e = n * 20 / (43 * 42)
    res["pairs"] = ((co[:, iu[0], iu[1]] - e) ** 2 / e).sum(axis=1)
    # the single counts, to tell what the pairs add: a pair statistic falls with the singles' one
    c1 = x.sum(axis=1)
    res["singles"] = ((c1 - n * 5 / 43) ** 2 / (n * 5 / 43)).sum(axis=1)
    # order statistics
    dev = mains.mean(axis=1) - MU                              # (H, 5)
    res["order"] = n * np.einsum("hi,ij,hj->h", dev, VINV, dev)
    # eras: before/after homogeneity of the counts
    for label, cut in CUTS.items():
        for kind, K, pick, arr in (("mains", 43, 5, x), ("balls", 16, 1, None)):
            if kind == "balls":
                a = np.stack([(balls[:, :cut] == b).sum(axis=1) for b in range(1, 17)], axis=1).astype(float)
                b_ = np.stack([(balls[:, cut:] == b).sum(axis=1) for b in range(1, 17)], axis=1).astype(float)
            else:
                a, b_ = arr[:, :cut].sum(axis=1).astype(float), arr[:, cut:].sum(axis=1).astype(float)
            tot = a + b_
            ea, eb = tot * cut / n, tot * (n - cut) / n
            with np.errstate(divide="ignore", invalid="ignore"):
                chi = np.where(ea > 0, (a - ea) ** 2 / ea, 0) + np.where(eb > 0, (b_ - eb) ** 2 / eb, 0)
            res[f"era {label} {kind}"] = chi.sum(axis=1)
    return res


def arrays(draws):
    return (np.array([sorted(d["main"]) for d in draws])[None], np.array([d["super"] for d in draws])[None])


def fair(rng, size):
    keys = rng.random((size, N, 43), dtype=np.float32)
    mains = np.sort(np.argpartition(keys, 4, axis=2)[:, :, :5] + 1, axis=2)
    balls = rng.integers(1, 17, size=(size, N))
    return mains, balls


rng = np.random.default_rng(seed)
r = {g: stats(*arrays(real[g])) for g in ("baloto", "revancha")}
f = {g: [] for g in ("baloto", "revancha")}
for begin in range(0, H, 500):
    size = min(500, H - begin)
    for g in f:
        f[g].append(stats(*fair(rng, size)))
f = {g: {k: np.concatenate([p[k] for p in parts]) for k in parts[0]} for g, parts in f.items()}

# pairs beyond singles: the part of the pair statistic the single counts do not explain (fair-history regression)
for g in f:
    slope, intercept = np.polyfit(f[g]["singles"], f[g]["pairs"], 1)
    f[g]["pairs beyond singles"] = f[g]["pairs"] - (intercept + slope * f[g]["singles"])
    r[g]["pairs beyond singles"] = r[g]["pairs"] - (intercept + slope * r[g]["singles"])
    r[g] = {k: r[g][k] for k in ["pairs", "singles", "pairs beyond singles"] + [k for k in r[g] if k not in ("pairs", "singles", "pairs beyond singles")]}
print("correlation of the pair and single statistics over fair histories:", round(float(np.corrcoef(f["baloto"]["singles"], f["baloto"]["pairs"])[0, 1]), 3))
report = {"nights": N, "histories": H, "cuts": CUTS, "tests": {}}
print(f"{N} nights a machine, {H} fair histories; nights before each cut: {CUTS}")
for key in r["baloto"]:
    row = {}
    for name in ("baloto", "revancha", "both"):
        if name == "both":
            rv, fv = r["baloto"][key][0] + r["revancha"][key][0], f["baloto"][key] + f["revancha"][key]
        else:
            rv, fv = r[name][key][0], f[name][key]
        row[name] = {"real": float(rv), "fair_mean": float(fv.mean()), "fair_sd": float(fv.std()),
                     "share_fair_at_or_above": float((fv >= rv).mean()), "share_fair_at_or_below": float((fv <= rv).mean())}
        v = row[name]
        print(f"  {key:24s} {name:9s} real {v['real']:9.2f}  fair {v['fair_mean']:9.2f} ± {v['fair_sd']:6.2f}  "
              f"fair ≥ real {v['share_fair_at_or_above']:.1%}, ≤ real {v['share_fair_at_or_below']:.1%}")
    report["tests"][key] = row
for g in ("baloto", "revancha"):
    mains = arrays(real[g])[0][0]
    report[f"{g}_sorted_means"] = [float(v) for v in mains.mean(axis=0)]
    print(f"  {g}: mean of the sorted numbers {np.round(mains.mean(axis=0), 2).tolist()} against {np.round(MU, 2).tolist()}")
json.dump(report, open(out, "w"), indent=1)
