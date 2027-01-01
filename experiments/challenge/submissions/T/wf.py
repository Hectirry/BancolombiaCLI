"""Walk-forward replay of the predictors in model.py on the design nights.

python wf.py dev                 -> every config on nights 401-700 (the only place where configs are compared)
python wf.py confirm <ball-cfg> <main-cfg> -> the frozen choice on nights 701-859, once
"""
import json
import sys

import numpy as np

from common import MACHINES, load
from model import CONFIGS, scores

DESIGN = "/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json"

# chance moments per machine-night
BALL_TOP2 = (2 / 16, 2 / 16 * 14 / 16)
BALL_RANK = (8.5, (16 ** 2 - 1) / 12)
MAIN_TOP5 = (25 / 43, 5 * (5 / 43) * (38 / 43) * (38 / 42))
MAIN_RANK = (22.0, (43 ** 2 - 1) / 12 / 5 * (38 / 42))


def night_metrics(bs, ms, mains_t, sup_t):
    border = np.argsort(-bs, kind="stable")
    brank = int(np.where(border == sup_t - 1)[0][0]) + 1
    morder = np.argsort(-ms, kind="stable")
    mrank = np.empty(43, int)
    mrank[morder] = np.arange(1, 44)
    r = mrank[mains_t - 1]
    return (float(brank <= 2), float(brank), float((r <= 5).sum()), float(r.mean()))


def replay(hist, cfgs, lo, hi):
    """Nights lo+1..hi (0-based draw indices lo..hi-1); returns {cfg: array (nights, machines, 4)}."""
    out = {c: np.zeros((hi - lo, 2, 4)) for c in cfgs}
    for t in range(lo, hi):
        for j, m in enumerate(MACHINES):
            mains, sup = hist[m]
            for c in cfgs:
                bs, ms = scores(c, mains[:t], sup[:t])
                out[c][t - lo, j] = night_metrics(bs, ms, mains[t], sup[t])
    return out


def zrow(arr):
    """arr (nights, machines, 4) -> list of (value, z) for the four metrics, machines pooled."""
    N = arr.shape[0] * arr.shape[1]
    res = []
    for k, (mu, var) in enumerate((BALL_TOP2, BALL_RANK, MAIN_TOP5, MAIN_RANK)):
        v = arr[:, :, k].mean()
        res.append((v, (v - mu) / np.sqrt(var / N)))
    return res


def show(name, arr):
    r = zrow(arr)
    print(f"{name:14s} top2 {r[0][0]:.4f} z {r[0][1]:+.2f} | ballrank {r[1][0]:.3f} z {r[1][1]:+.2f} | "
          f"top5 {r[2][0]:.4f} z {r[2][1]:+.2f} | mainrank {r[3][0]:.3f} z {r[3][1]:+.2f}")
    return r


if __name__ == "__main__":
    hist, dates = load(DESIGN)
    if sys.argv[1] == "dev":
        res = replay(hist, list(CONFIGS), 400, 700)
        print("DEV nights 401-700, both machines pooled (600 machine-nights). chance: top2 0.1250, "
              "ballrank 8.5, top5 0.5814, mainrank 22")
        table = {}
        for c in CONFIGS:
            r = show(c, res[c])
            # hit-side composite: + for more hits, - for larger rank
            table[c] = dict(ball=r[0][1] - r[1][1], main=r[2][1] - r[3][1],
                            metrics=[[float(a), float(b)] for a, b in r])
        for j, m in enumerate(MACHINES):
            print("--", m)
            for c in CONFIGS:
                show(c, res[c][:, j:j + 1])
        json.dump(table, open("results/dev.json", "w"), indent=1)
        print("composite (z top2 - z rank | z top5 - z rank):")
        for c, v in table.items():
            print(f"  {c:14s} ball {v['ball']:+.2f}  main {v['main']:+.2f}")
    else:
        bc, mc = sys.argv[2], sys.argv[3]
        res = replay(hist, sorted({bc, mc}), 700, 859)
        print("CONFIRM nights 701-859 (318 machine-nights)")
        rb = show("balls:" + bc, res[bc])
        rm = show("mains:" + mc, res[mc])
        for j, m in enumerate(MACHINES):
            print("--", m)
            show("balls:" + bc, res[bc][:, j:j + 1])
            show("mains:" + mc, res[mc][:, j:j + 1])
        json.dump(dict(ball_cfg=bc, main_cfg=mc,
                       ball=[[float(a), float(b)] for a, b in rb[:2]],
                       main=[[float(a), float(b)] for a, b in rm[2:]]),
                  open("results/confirm.json", "w"), indent=1)
