"""Descriptive tables written AFTER predict.py was frozen. Nothing here feeds back into the predictor."""
import os, pickle, math
import numpy as np
from scipy.stats import spearmanr, binom
from common import load, MACHINES, evaluate, fmt, shrink_logloss, ranks_of, ranking
from features import feats, FEATURES

HERE = os.path.dirname(os.path.abspath(__file__))
data = load()
FILES = {
    "1 chronos-tiny/ind": "scores_chronos_tiny_ind.pkl",
    "2 chronos-tiny/roll": "scores_chronos_tiny_roll.pkl",
    "3 chronos-small/ind": "scores_chronos_small_ind.pkl",
    "4 chronos-small/roll": "scores_chronos_small_roll.pkl",
    "5 tabpfn-v2/lag8": "scores_tabpfn.pkl",
    "6 distilgpt2/in-context": "scores_lm_400_859.pkl",
}
C = {k: pickle.load(open(os.path.join(HERE, f), "rb")) for k, f in FILES.items()}
SB = {m: {} for m in MACHINES}
SM = {m: {} for m in MACHINES}
for mi, m in enumerate(MACHINES):
    for i in range(400, 859):
        SB[m][i] = -np.mean([ranks_of(c[0][m][i], i * 2 + mi) for c in C.values()], axis=0)
        SM[m][i] = -np.mean([ranks_of(c[1][m][i], i * 2 + mi + 7) for c in C.values()], axis=0)
C["7 rank-average of 6"] = (SB, SM)

for label, nights in (("CONFIRM 701-859 (post hoc for 1-5 and 7)", range(700, 859)), ("ALL 401-859", range(400, 859))):
    print(f"=== {label}, pooled ===")
    for name, (sb, sm) in C.items():
        r = evaluate(sb, sm, data, nights)
        print(f"{name:24s} {fmt(r['pooled'])}")
        print(f"{'':24s}   per machine: " + "; ".join(
            f"{m}: top2 {r[m]['top2']}/{r[m]['n']} z {r[m]['top2_z']:+.2f}, rank z {r[m]['brank_z']:+.2f}, top5 z {r[m]['top5_z']:+.2f}, mrank z {r[m]['mrank_z']:+.2f}" for m in MACHINES))

print("\n=== TabPFN mixing weight, confirm nights (dev optimum was lam=0.5 for mains) ===")
sh = shrink_logloss(*C["5 tabpfn-v2/lag8"], data, range(700, 859))
print({k: (round(a, 4), round(b, 4)) for k, (a, b) in sh.items()}, "constants", round(math.log(16), 4), round(math.log(43), 4))

print("\n=== What do the models track? Spearman of score with lag features, nights 401-700, every 5th night ===")
for name in ("1 chronos-tiny/ind", "3 chronos-small/ind", "2 chronos-tiny/roll", "5 tabpfn-v2/lag8", "6 distilgpt2/in-context"):
    for kind, j in (("xb", 0), ("xm", 1)):
        F, s, lab = [], [], []
        for mi, m in enumerate(MACHINES):
            o = MACHINES[1 - mi]
            for i in range(400, 700, 5):
                F.append(feats(data[m][kind][:i], data[o][kind][:i])); s.append(C[name][j][m][i]); lab.append(np.arange(1, len(C[name][j][m][i]) + 1))
        F, s, lab = np.concatenate(F), np.concatenate(s), np.concatenate(lab)
        cors = {n: round(float(spearmanr(F[:, k], s, nan_policy="omit")[0]), 2) for k, n in enumerate(FEATURES)}
        cors["label (the number itself)"] = round(float(spearmanr(lab, s)[0]), 2)
        print(f"{name:24s} {'balls' if j == 0 else 'mains'}: {cors}")

print("\n=== distilgpt2: how varied are its picks? nights 401-859 ===")
sb, sm = C["6 distilgpt2/in-context"]
for mi, m in enumerate(MACHINES):
    top2 = [tuple(ranking(sb[m][i], i * 2 + mi)[:2]) for i in range(400, 859)]
    top5 = [ranking(sm[m][i], i * 2 + mi + 7)[:5] for i in range(400, 859)]
    last_ball = [int(np.argmax(data[m]["xb"][i - 1])) + 1 for i in range(400, 859)]
    in_last = np.mean([lb in t for lb, t in zip(last_ball, top2)])
    cb = np.bincount(np.array(top2).ravel(), minlength=17)[1:]
    cm = np.bincount(np.array(top5).ravel(), minlength=44)[1:]
    last5 = np.mean([len(set(t) & set((np.flatnonzero(data[m]["xm"][i - 1]) + 1).tolist())) for t, i in zip(top5, range(400, 859))])
    print(f"{m}: top-2 contains the previous night's ball on {in_last:.1%} of nights (12.5% if unrelated); "
          f"share of top-2 slots per ball: max {cb.max()/cb.sum():.1%} (ball {cb.argmax()+1}), min {cb.min()/cb.sum():.1%} (ball {cb.argmin()+1})")
    print(f"   top-5 mains: {last5:.2f} of the 5 come from the previous night's draw (0.58 if unrelated); "
          f"most picked numbers {[(int(k)+1, int(cm[k])) for k in np.argsort(-cm)[:6]]}, never picked: {[int(k)+1 for k in np.flatnonzero(cm == 0)]}")

print("\n=== exact binomial tails for the single most extreme dev cell (chronos-tiny/ind, Revancha top-2) ===")
print("dev: P(X <= 20 | 300, 1/8) =", round(float(binom.cdf(20, 300, 0.125)), 5))
