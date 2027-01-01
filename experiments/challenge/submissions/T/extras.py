"""Follow-ups run after the main scan (each counted in REPORT.md):
1. the unusually LOW maximum coherence between twin indicator series, against a fair machine and
   against circular shifts of the real Revancha (real marginals, pairing broken);
2. split-half replication of the summary ACF patterns (lags 1-20);
3. the weekday x Super Balota table of Baloto, cell by cell;
4. the second (and last) look at 701-859: sum-tilt on the Revancha mains (rule in
   results/second-look-rule.txt, written before the look).
"""
import numpy as np
from scipy import signal

from common import MACHINES, SUMMARY_NAMES, fair_history, load, summaries
from model import scores
from scan import calendar, series_matrix
from wf import night_metrics, zrow

hist, dates = load("/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json")
days, wd, month = calendar(dates)
n = len(dates)

# 1 ---------------------------------------------------------------------------------------------
Z, names = series_matrix(hist)


def coh(Z):
    f, C = signal.coherence(Z[:59], Z[59:], nperseg=128, noverlap=64, axis=1)
    return C[:, 1:]


C = coh(Z)
rng = np.random.default_rng(5)
mx = np.array([coh(series_matrix(fair_history(n, rng))[0]).max() for _ in range(300)])
sh = np.array([coh(np.vstack([Z[:59], np.roll(Z[59:], rng.integers(30, n - 30), axis=1)])).max() for _ in range(300)])
print(f"1. twin coherence max: real {C.max():.3f}; fair median {np.median(mx):.3f} "
      f"[{np.quantile(mx, .025):.3f}, {np.quantile(mx, .975):.3f}], P(fair <= real) {(mx <= C.max()).mean():.3f}; "
      f"circular-shift median {np.median(sh):.3f}, P(shift <= real) {(sh <= C.max()).mean():.3f}; "
      f"mean coherence real {C.mean():.4f}")

# 2 ---------------------------------------------------------------------------------------------


def acf(y, K=20):
    y = (y - y.mean()) / y.std()
    return np.array([(y[:-k] * y[k:]).sum() / (y * y).sum() for k in range(1, K + 1)])


def split_corr(h):
    out = []
    for m in MACHINES:
        for row in summaries(*h[m]):
            out.append(np.corrcoef(acf(row[:429]), acf(row[429:]))[0, 1])
    return np.array(out)


real = split_corr(hist)
rng = np.random.default_rng(11)
mc = np.array([split_corr(fair_history(n, rng)) for _ in range(500)])
print(f"2. split-half correlation of the ACF pattern (nights 1-429 vs 430-859); fair sd {mc.std():.3f}")
for nm, r, col in zip([m[0].upper() + "-" + k for m in MACHINES for k in SUMMARY_NAMES], real, mc.T):
    print(f"   {nm:14s} r = {r:+.3f}  p(upper) = {(col >= r).mean():.3f}")
print(f"   max over 10: real {real.max():+.3f}, P(fair max >= real) {(mc.max(1) >= real.max()).mean():.3f}; "
      f"mean over 10: real {real.mean():+.3f}, p {(mc.mean(1) >= real.mean()).mean():.3f}")

# 3 ---------------------------------------------------------------------------------------------
sup = hist["baloto"][1]
T = np.zeros((3, 16), int)
np.add.at(T, (wd, sup - 1), 1)
print("3. Baloto nights Mon/Wed/Sat:", T.sum(1), "| ball 10:", T[:, 9], "| ball 15:", T[:, 14], "| ball 7:", T[:, 6])
T2 = T[1:].astype(float)
E = T2.sum(1, keepdims=True) * T2.sum(0, keepdims=True) / T2.sum()
print(f"   Wednesday against Saturday only: chi2(15) = {((T2 - E) ** 2 / E).sum():.1f}")

# 4 ---------------------------------------------------------------------------------------------
mains, sup = hist["revancha"]
arr = np.zeros((159, 1, 4))
for t in range(700, 859):
    bs, ms = scores("sum-tilt", mains[:t], sup[:t])
    arr[t - 700, 0] = night_metrics(bs, ms, mains[t], sup[t])
r = zrow(arr)
print(f"4. second look, sum-tilt on Revancha mains, nights 701-859: top-5 {r[2][0]:.4f} (z {r[2][1]:+.2f}), "
      f"mean rank {r[3][0]:.3f} (z {r[3][1]:+.2f})")
