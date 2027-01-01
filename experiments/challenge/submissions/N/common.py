"""Shared harness: data loading, tie-free ranking, the protocol's four metrics, log loss."""
import json
import math
import numpy as np

DESIGN = "/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json"
MACHINES = ("baloto", "revancha")
NB, NM = 16, 43


def load(path=DESIGN):
    d = json.load(open(path))
    out = {}
    for m in MACHINES:
        rows = d[m]
        n = len(rows)
        xb = np.zeros((n, NB), dtype=np.float32)
        xm = np.zeros((n, NM), dtype=np.float32)
        for i, r in enumerate(rows):
            xb[i, r["super"] - 1] = 1.0
            for v in r["main"]:
                xm[i, v - 1] = 1.0
        out[m] = {"xb": xb, "xm": xm, "n": n}
    assert out["baloto"]["n"] == out["revancha"]["n"]
    return out


def tiebreak(n_items, key):
    """Deterministic pseudo-random jitter in [0,1) per item, depending only on (key, item)."""
    rng = np.random.default_rng(1_000_003 * int(key) + n_items)
    return rng.random(n_items)


def ranking(scores, key):
    """Full ranking (1-based labels), best first; ties broken by a fixed function of key."""
    s = np.asarray(scores, dtype=np.float64)
    j = tiebreak(len(s), key)
    order = np.lexsort((j, -s))  # primary: -s ascending (score descending); secondary: jitter
    return [int(i) + 1 for i in order]


def ranks_of(scores, key):
    """rank (1 = best) of each item."""
    order = np.array(ranking(scores, key)) - 1
    r = np.empty(len(order), dtype=np.int64)
    r[order] = np.arange(1, len(order) + 1)
    return r


# chance moments
TOP2_P = 2 / 16
BALLRANK_MEAN, BALLRANK_VAR = 8.5, (16 ** 2 - 1) / 12
TOP5_MEAN = 25 / 43
TOP5_VAR = 5 * (5 / 43) * (38 / 43) * (38 / 42)
MAINRANK_MEAN = 22.0
MAINRANK_VAR = ((43 ** 2 - 1) / 12) / 5 * (38 / 42)  # mean of 5 without replacement from 1..43


def evaluate(SB, SM, data, nights, tag=""):
    """SB[m][i] (16,), SM[m][i] (43,) = scores for 0-based target index i (night i+1).
    nights = iterable of 0-based indices. Returns dict of pooled (both machines) metrics."""
    res = {}
    tot = {"n": 0, "top2": 0, "brank": 0.0, "top5": 0, "mrank": 0.0, "bll": 0.0, "mll": 0.0, "nll": 0}
    for mi, m in enumerate(MACHINES):
        xb, xm = data[m]["xb"], data[m]["xm"]
        c = {"n": 0, "top2": 0, "brank": 0.0, "top5": 0, "mrank": 0.0, "bll": 0.0, "mll": 0.0, "nll": 0}
        for i in nights:
            if i not in SB[m]:
                continue
            sb, sm = SB[m][i], SM[m][i]
            key = i * 2 + mi
            rb = ranks_of(sb, key)
            rm = ranks_of(sm, key + 7)
            ball = int(np.argmax(xb[i]))
            drawn = np.flatnonzero(xm[i])
            c["n"] += 1
            c["top2"] += int(rb[ball] <= 2)
            c["brank"] += float(rb[ball])
            c["top5"] += int((rm[drawn] <= 5).sum())
            c["mrank"] += float(rm[drawn].mean())
            # log loss on normalised non-negative scores (only meaningful if scores are probabilities)
            pb = np.clip(np.asarray(sb, dtype=np.float64), 1e-9, None)
            pm = np.clip(np.asarray(sm, dtype=np.float64), 1e-9, None)
            if np.all(np.isfinite(pb)) and np.all(np.isfinite(pm)) and np.min(sb) >= 0 and np.min(sm) >= 0:
                pb, pm = pb / pb.sum(), pm / pm.sum()
                c["bll"] += -math.log(pb[ball])
                c["mll"] += float(-np.log(pm[drawn]).mean())
                c["nll"] += 1
        res[m] = summarise(c)
        for k in tot:
            tot[k] += c[k]
    res["pooled"] = summarise(tot)
    return res


def summarise(c):
    n = c["n"]
    if n == 0:
        return {"n": 0}
    out = {"n": n}
    out["top2"] = c["top2"]
    out["top2_z"] = (c["top2"] - n * TOP2_P) / math.sqrt(n * TOP2_P * (1 - TOP2_P))
    out["brank"] = c["brank"] / n
    out["brank_z"] = -(c["brank"] / n - BALLRANK_MEAN) / math.sqrt(BALLRANK_VAR / n)  # + = good
    out["top5"] = c["top5"] / n
    out["top5_z"] = (c["top5"] / n - TOP5_MEAN) / math.sqrt(TOP5_VAR / n)
    out["mrank"] = c["mrank"] / n
    out["mrank_z"] = -(c["mrank"] / n - MAINRANK_MEAN) / math.sqrt(MAINRANK_VAR / n)  # + = good
    if c["nll"]:
        out["ball_logloss"] = c["bll"] / c["nll"]
        out["main_logloss"] = c["mll"] / c["nll"]
    out["zsum"] = out["top2_z"] + out["brank_z"] + out["top5_z"] + out["mrank_z"]
    return out


def fmt(r):
    s = (f"n={r['n']:4d}  top2 {r['top2']:3d} (exp {r['n']*TOP2_P:.1f}, z {r['top2_z']:+.2f})  "
         f"ball rank {r['brank']:.3f} (8.5, z {r['brank_z']:+.2f})  "
         f"top5 mains {r['top5']:.4f} (0.5814, z {r['top5_z']:+.2f})  "
         f"main rank {r['mrank']:.3f} (22, z {r['mrank_z']:+.2f})  zsum {r['zsum']:+.2f}")
    if "ball_logloss" in r:
        s += f"  LL ball {r['ball_logloss']:.4f} (ln16 {math.log(16):.4f})  LL main {r['main_logloss']:.4f} (ln43 {math.log(43):.4f})"
    return s


def report(name, SB, SM, data, splits=(("dev 401-700", range(400, 700)), ("confirm 701-859", range(700, 859)))):
    out = {}
    for label, nights in splits:
        r = evaluate(SB, SM, data, nights)
        out[label] = r
        for k in ("pooled", "baloto", "revancha"):
            if r[k]["n"]:
                print(f"{name:28s} {label:16s} {k:8s} {fmt(r[k])}")
    return out


def shrink_logloss(SB, SM, data, nights, lams=(0.0, 0.02, 0.05, 0.1, 0.25, 0.5, 1.0)):
    """log loss of (1-lam)*uniform + lam*normalised score, pooled over machines."""
    out = {}
    for lam in lams:
        bll = mll = 0.0
        n = 0
        for m in MACHINES:
            xb, xm = data[m]["xb"], data[m]["xm"]
            for i in nights:
                if i not in SB[m]:
                    continue
                pb = np.clip(np.asarray(SB[m][i], dtype=np.float64), 1e-9, None)
                pm = np.clip(np.asarray(SM[m][i], dtype=np.float64), 1e-9, None)
                pb = (1 - lam) / NB + lam * pb / pb.sum()
                pm = (1 - lam) / NM + lam * pm / pm.sum()
                bll += -math.log(pb[int(np.argmax(xb[i]))])
                mll += float(-np.log(pm[np.flatnonzero(xm[i])]).mean())
                n += 1
        out[lam] = (bll / n, mll / n)
    return out
