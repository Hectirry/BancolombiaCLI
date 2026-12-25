"""Lagged mutual information between simple features of night t-k and the draw of night t,
with a permutation baseline (the target nights are shuffled, which keeps both marginals and
kills any dependence across time).  Design nights only.
Usage: python mi.py <design.json> [n_perm]
"""
import json
import sys
import numpy as np

from common import load

NPERM = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
rng = np.random.default_rng(859)
data = load(sys.argv[1])
n = len(data["baloto"]["balls"])


def tercile(x):
    q = np.quantile(x, [1 / 3, 2 / 3])
    return np.digitize(x, q, right=True)


def feats(m, o):
    d, e = data[m], data[o]
    mains = d["mains"]
    dec = np.minimum((mains + 1) // 10, 4)
    deccount = np.stack([(dec == k).sum(axis=1) for k in range(5)], axis=1)
    return {
        "ball": d["balls"], "ball_quartile": d["balls"] // 4, "other_ball": e["balls"],
        "sum_tercile": tercile(mains.sum(axis=1)),
        "amplitude_tercile": tercile(mains[:, -1] - mains[:, 0]),
        "n_odd": ((mains + 1) % 2).sum(axis=1), "n_low(<=21)": (mains < 21).sum(axis=1),
        "fullest_decade": deccount.argmax(axis=1),
    }


def mi_cat(f, y, F, Y):
    c = np.bincount(f * Y + y, minlength=F * Y).reshape(F, Y).astype(float)
    p = c / c.sum()
    pf, py = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log2(p[nz] / (pf @ py)[nz])).sum())


def mi_mains(f, X, F):
    """sum over the 43 numbers of I(feature; indicator of the number), in bits"""
    oh = np.zeros((len(f), F))
    oh[np.arange(len(f)), f] = 1
    c1 = oh.T @ X  # (F, 43)
    nf = oh.sum(0)[:, None]
    c0 = nf - c1
    N = len(f)
    tot = 0.0
    for c in (c1, c0):
        p = c / N
        pm = p.sum(0, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            term = np.where(p > 0, p * np.log2(p / ((nf / N) * pm)), 0.0)
        tot += term.sum()
    return float(tot)


rows = []
for m, o in (("baloto", "revancha"), ("revancha", "baloto")):
    fs = feats(m, o)
    targets = {"ball": fs["ball"], "ball_quartile": fs["ball_quartile"],
               "sum_tercile": fs["sum_tercile"], "mains(43 indicators)": None}
    X = data[m]["X"].astype(float)
    for lag in (1, 2, 3):
        idx_t = np.arange(lag, n)
        perms = [rng.permutation(len(idx_t)) for _ in range(NPERM)]
        for fname, f in fs.items():
            F = int(f.max()) + 1
            fl = f[: n - lag]
            for tname, y in targets.items():
                if y is None:
                    Xt = X[idx_t]
                    obs = mi_mains(fl, Xt, F)
                    base = np.array([mi_mains(fl, Xt[p], F) for p in perms])
                else:
                    Y = int(y.max()) + 1
                    yt = y[idx_t]
                    obs = mi_cat(fl, yt, F, Y)
                    base = np.array([mi_cat(fl, yt[p], F, Y) for p in perms])
                p = float((np.sum(base >= obs) + 1) / (NPERM + 1))
                rows.append({"machine": m, "lag": lag, "feature": fname, "target": tname,
                             "MI_bits": round(obs, 5), "perm_mean": round(float(base.mean()), 5),
                             "z": round(float((obs - base.mean()) / base.std()), 2), "p": round(p, 4)})
ps = np.array([r["p"] for r in rows])
summary = {"tests": len(rows), "n_perm": NPERM, "below_0.05": int((ps < 0.05).sum()),
           "expected_below_0.05": round(0.05 * len(rows), 2), "below_0.01": int((ps < 0.01).sum()),
           "min_p": float(ps.min()), "bonferroni_threshold": 0.05 / len(rows),
           "smallest": sorted(rows, key=lambda r: r["p"])[:6]}
json.dump({"summary": summary, "rows": rows}, open("results_mi.json", "w"), indent=1)
for k, v in summary.items():
    if k != "smallest":
        print(k, v)
for r in summary["smallest"]:
    print(r)
