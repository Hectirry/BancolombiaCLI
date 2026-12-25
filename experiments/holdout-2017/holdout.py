"""
The 2017 nights as a holdout for every static hint the study has.

73 Baloto nights (2017-04-22 .. 2017-12-30) and 18 Revancha nights (from 2017-11-01) of the current
game were never read by any tool here (`fetch.ts`). They come BEFORE the dataset, so a rule cannot be
replayed walk-forward into them; what they can judge is anything that claims the machines have a
lasting preference, by asking 2018-2026 to "predict" 2017. The tests were written here before any
statistic was computed on these nights:

  A  balls, hot order    the sixteen ordered by their 2018-2026 count on the same machine, most drawn
                         first: hits of the first two and first three, mean rank of the ball drawn
  B  numbers, hot order  the 43 ordered the same way: matches of the five most drawn, of the five least
                         drawn ("cold", the direction the dispersion study pointed at), mean rank
  C  correlation         between the 43 counts of 2017 and those of 2018-2026 (Baloto)
  D  evenness            Pearson statistic of Baloto's 43 counts with the 2017 nights added: on 1 009
                         nights only 2.1 % of fair machines were as even. A real evenness should make
                         that share fall; chance should let it drift back towards the middle
  E  ball 10             appearances on Baloto in 2017 (the trailing-scan watch item: 25 of the last 200)
  F  lag 2               numbers shared by a Baloto draw and the one two draws earlier (the dispersion
                         study found too few: 0.5214 against 0.5814, z -2.77)

Chance: a ball in the first k of an order hits with probability k/16; five numbers match 25/43 a draw.

  python -I holdout.py <all.json> <nights-2017.json> <out.json> [histories=20000] [seed=5]
"""
import json, sys
from math import sqrt, comb
import numpy as np

allp, holdp, outp = sys.argv[1:4]
H = int(sys.argv[4]) if len(sys.argv) > 4 else 20000
rng = np.random.default_rng(int(sys.argv[5]) if len(sys.argv) > 5 else 5)
later, hold = json.load(open(allp)), json.load(open(holdp))
# the judge is 2018-2026 only, whatever the export holds (the dataset has started in 2017 since the merge)
later = {g: [d for d in later[g] if d["date"] >= "2018-01-03"] for g in ("baloto", "revancha")}
VAR5 = 5 * (5 / 43) * (38 / 43) * (38 / 42)          # variance of the matches of five fixed numbers
VARRANK = (43 + 1) * (43 - 5) / 12 / 5               # variance of the mean rank of five drawn of 43


def counts(draws, size, key):
    c = np.zeros(size + 1)
    for d in draws:
        for v in (d[key] if key == "main" else [d[key]]):
            c[v] += 1
    return c[1:]


def order(c):                                        # most drawn first; ties to the lower number
    return [int(i) + 1 for i in np.lexsort((np.arange(len(c)), -c))]


def binom_two_sided(k, n, p):
    pmf = [comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(n + 1)]
    return float(sum(q for q in pmf if q <= pmf[k] * (1 + 1e-9)))


report = {"histories": H}
for g in ("baloto", "revancha"):
    past, test = later[g], hold[g]
    n = len(test)
    balls, mains = order(counts(past, 16, "super")), order(counts(past, 43, "main"))
    brank = {b: i + 1 for i, b in enumerate(balls)}
    mrank = {m: i + 1 for i, m in enumerate(mains)}
    top2 = sum(d["super"] in balls[:2] for d in test)
    top3 = sum(d["super"] in balls[:3] for d in test)
    meanb = float(np.mean([brank[d["super"]] for d in test]))
    hot5 = float(np.mean([len(set(d["main"]) & set(mains[:5])) for d in test]))
    cold5 = float(np.mean([len(set(d["main"]) & set(mains[-5:])) for d in test]))
    meanm = float(np.mean([np.mean([mrank[m] for m in d["main"]]) for d in test]))
    r = {
        "nights": n, "ball_order": balls, "hot_five": mains[:5], "cold_five": mains[-5:],
        "A_top2": [top2, n * 2 / 16, (top2 - n / 8) / sqrt(n * (1 / 8) * (7 / 8))],
        "A_top3": [top3, n * 3 / 16, (top3 - n * 3 / 16) / sqrt(n * (3 / 16) * (13 / 16))],
        "A_mean_rank": [meanb, 8.5, (8.5 - meanb) / sqrt(21.25 / n)],
        "B_hot5": [hot5, 25 / 43, (hot5 - 25 / 43) / sqrt(VAR5 / n)],
        "B_cold5": [cold5, 25 / 43, (cold5 - 25 / 43) / sqrt(VAR5 / n)],
        "B_mean_rank": [meanm, 22.0, (22.0 - meanm) / sqrt(VARRANK / n)],
    }
    report[g] = r
    print(f"{g}: {n} nights of 2017 judged by the 2018-2026 order (balls {balls[:3]}…, hot five {mains[:5]}, cold five {mains[-5:]})")
    for k, (v, e, z) in ((k, r[k]) for k in ("A_top2", "A_top3", "A_mean_rank", "B_hot5", "B_cold5", "B_mean_rank")):
        print(f"   {k:12s} {v:8.4f} against {e:8.4f}  z {z:+.2f}")

# pooled A and B (z's of sums over both machines)
pool = {}
for k, var in (("A_top2", lambda n: n * (1 / 8) * (7 / 8)), ("A_top3", lambda n: n * (3 / 16) * (13 / 16))):
    got = sum(report[g][k][0] for g in ("baloto", "revancha")); exp = sum(report[g][k][1] for g in ("baloto", "revancha"))
    pool[k] = [got, exp, (got - exp) / sqrt(sum(var(report[g]["nights"]) for g in ("baloto", "revancha")))]
N = sum(report[g]["nights"] for g in ("baloto", "revancha"))
for k, e, v, sign in (("A_mean_rank", 8.5, 21.25, -1), ("B_hot5", 25 / 43, VAR5, 1), ("B_cold5", 25 / 43, VAR5, 1), ("B_mean_rank", 22.0, VARRANK, -1)):
    got = sum(report[g][k][0] * report[g]["nights"] for g in ("baloto", "revancha")) / N
    pool[k] = [got, e, sign * (got - e) / sqrt(v / N)]
report["pooled"] = {"nights": N, **pool}
print(f"both machines: {N} draws")
for k, (v, e, z) in pool.items():
    print(f"   {k:12s} {v:8.4f} against {e:8.4f}  z {z:+.2f}")

# C, D, F by simulation of fair 2017s (Baloto), the later counts held fixed
past, test = later["baloto"], hold["baloto"]
n = len(test)
c_late, c_2017 = counts(past, 43, "main"), counts(test, 43, "main")
keys = rng.random((H, n, 43), dtype=np.float32)
sim = np.argpartition(keys, 4, axis=2)[:, :, :5]                         # (H, n, 5) numbers 0..42
simc = np.zeros((H, 43))
for j in range(5):
    np.add.at(simc, (np.repeat(np.arange(H), n), sim[:, :, j].ravel()), 1)
corr = lambda c: np.corrcoef(c, c_late)[0, 1]
real_corr = float(corr(c_2017)); fair_corr = np.array([corr(c) for c in simc])
chi = lambda c, nights: (((c - nights * 5 / 43) ** 2) / (nights * 5 / 43)).sum(axis=-1) * (42 / 38)   # without-replacement correction
real_alone, fair_alone = float(chi(c_2017, n)), chi(simc, n)
m = len(past)
real_joint, fair_joint_given = float(chi(c_2017 + c_late, n + m)), chi(simc + c_late, n + m)
# the share of fair machines as even over all n+m nights (both parts redrawn)
keys2 = None
fair_full = []
for begin in range(0, H, 1000):
    size = min(1000, H - begin)
    k2 = rng.random((size, n + m, 43), dtype=np.float32)
    s2 = np.argpartition(k2, 4, axis=2)[:, :, :5]
    c2 = np.zeros((size, 43))
    for j in range(5):
        np.add.at(c2, (np.repeat(np.arange(size), n + m), s2[:, :, j].ravel()), 1)
    fair_full.append(np.stack([chi(c2, n + m)], axis=1))
fair_full = np.concatenate(fair_full)[:, 0]
real_late = float(chi(c_late, m))
lag2 = float(np.mean([len(set(test[i]["main"]) & set(test[i - 2]["main"])) for i in range(2, n)]))
onehot = np.zeros((H, n, 43), dtype=np.float32); np.put_along_axis(onehot, sim, 1, axis=2)
fair_lag2 = (onehot[:, 2:] * onehot[:, :-2]).sum(axis=2).mean(axis=1)
ten = sum(d["super"] == 10 for d in test)
report["baloto_extra"] = {
    "C_corr": [real_corr, float(fair_corr.mean()), float(fair_corr.std()), float((fair_corr <= real_corr).mean())],
    "D_chi2_2017_alone": [real_alone, float(fair_alone.mean()), float(fair_alone.std()), float((fair_alone <= real_alone).mean())],
    "D_chi2_2018_2026": real_late,
    "D_chi2_with_2017": [real_joint, float(fair_full.mean()), float(fair_full.std()), float((fair_full <= real_joint).mean())],
    "D_share_of_fair_2017s_that_leave_it_at_or_below": float((fair_joint_given <= real_joint).mean()),
    "E_ball10": [ten, n / 16, binom_two_sided(ten, n, 1 / 16)],
    "F_lag2": [lag2, 25 / 43, float(fair_lag2.std()), float((fair_lag2 <= lag2).mean())],
}
x = report["baloto_extra"]
print(f"Baloto, {H} fair 2017s:")
print(f"   C  correlation of counts 2017 vs 2018-2026: {x['C_corr'][0]:+.3f} (fair {x['C_corr'][1]:+.3f} ± {x['C_corr'][2]:.3f}; fair ≤ real {x['C_corr'][3]:.1%})")
print(f"   D  Pearson 2017 alone {x['D_chi2_2017_alone'][0]:.2f} (fair {x['D_chi2_2017_alone'][1]:.2f} ± {x['D_chi2_2017_alone'][2]:.2f}; fair ≤ real {x['D_chi2_2017_alone'][3]:.1%})")
print(f"      Pearson 2018-2026 {x['D_chi2_2018_2026']:.2f} -> with 2017 {x['D_chi2_with_2017'][0]:.2f} (fair {x['D_chi2_with_2017'][1]:.2f} ± {x['D_chi2_with_2017'][2]:.2f}; fair machines as even: {x['D_chi2_with_2017'][3]:.1%})")
print(f"      fair 2017s that would leave the joint statistic at or below the real one: {x['D_share_of_fair_2017s_that_leave_it_at_or_below']:.1%}")
print(f"   E  ball 10: {x['E_ball10'][0]} against {x['E_ball10'][1]:.2f} (exact two-sided p {x['E_ball10'][2]:.2f})")
print(f"   F  lag-2 overlap {x['F_lag2'][0]:.4f} against {x['F_lag2'][1]:.4f} ± {x['F_lag2'][2]:.4f} (fair ≤ real {x['F_lag2'][3]:.1%})")
json.dump(report, open(outp, "w"), indent=1)
