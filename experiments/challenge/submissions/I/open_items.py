"""Closes two OPEN registry items on the design nights (1-859), each against a fair-machine
Monte Carlo baseline:
  1. permutation (ordinal-pattern) entropy and recurrence quantification,
  2. a NIST SP 800-22 subset on provably unbiased binary encodings.
Usage: python open_items.py <design.json> [n_mc]
"""
import json
import math
import sys
import numpy as np
from math import comb, factorial
from scipy.special import erfc, gammaincc

from common import load

NMC = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
rng = np.random.default_rng(20260107)
data = load(sys.argv[1])
n = len(data["baloto"]["balls"])
out = {"n_nights": n, "n_mc": NMC}


def fair_history(n):
    balls = rng.integers(0, 16, size=n)
    mains = np.sort(np.argsort(rng.random((n, 43)), axis=1)[:, :5], axis=1)
    return balls, mains


def two_sided(obs, sims):
    sims = np.asarray(sims)
    lo = (np.sum(sims <= obs) + 1) / (len(sims) + 1)
    hi = (np.sum(sims >= obs) + 1) / (len(sims) + 1)
    return float(min(1.0, 2 * min(lo, hi)))


# ------------------------------------------------------------------ 1a. permutation entropy
def perm_entropy(x, d):
    win = np.lib.stride_tricks.sliding_window_view(x, d)
    pat = np.argsort(win, axis=1, kind="stable")  # ties broken by time order, same in the MC
    codes = pat @ (d ** np.arange(d))
    _, c = np.unique(codes, return_counts=True)
    p = c / c.sum()
    return float(-(p * np.log(p)).sum() / math.log(factorial(d)))


def summaries(balls, mains):
    return {"super": balls, "sum": mains.sum(axis=1), "amplitude": mains[:, -1] - mains[:, 0]}


sims = [summaries(*fair_history(n)) for _ in range(NMC)]
pe = []
for series in ("super", "sum", "amplitude"):
    for d in (3, 4, 5):
        base = np.array([perm_entropy(s[series], d) for s in sims])
        for m in ("baloto", "revancha"):
            obs = perm_entropy(summaries(data[m]["balls"], data[m]["mains"])[series], d)
            pe.append({"machine": m, "series": series, "order": d, "H_norm": round(obs, 5),
                       "fair_median": round(float(np.median(base)), 5),
                       "fair_2.5": round(float(np.quantile(base, 0.025)), 5),
                       "fair_97.5": round(float(np.quantile(base, 0.975)), 5),
                       "z": round(float((obs - base.mean()) / base.std()), 2),
                       "p": round(two_sided(obs, base), 4)})
out["permutation_entropy"] = pe


# ------------------------------------------------------------------ 1b. recurrence (RQA)
def rqa(R):
    """R: symmetric boolean recurrence matrix.  Main diagonal excluded.  Returns recurrence
    rate, determinism (share of recurrence points on diagonal lines of length >= 2) and the
    longest diagonal line."""
    N = R.shape[0]
    R = R.copy()
    np.fill_diagonal(R, False)
    tot = R.sum()
    nxt = np.zeros_like(R)
    nxt[:-1, :-1] = R[1:, 1:]
    prv = np.zeros_like(R)
    prv[1:, 1:] = R[:-1, :-1]
    det = (R & (nxt | prv)).sum() / tot
    L = R
    lmax = 1
    while True:
        L = L[:-1, :-1] & R[lmax:, lmax:]
        if not L.any():
            break
        lmax += 1
    return tot / (N * (N - 1)), float(det), lmax


def rec_ball(balls):
    return balls[:, None] == balls[None, :]


def rec_main(mains):
    X = np.zeros((len(mains), 43), dtype=np.int32)
    X[np.arange(len(mains))[:, None], mains] = 1
    return (X @ X.T) >= 2  # two nights "recur" when they share at least two numbers


NR = NMC
base_b, base_m = [], []
for _ in range(NR):
    b, mm = fair_history(n)
    base_b.append(rqa(rec_ball(b)))
    base_m.append(rqa(rec_main(mm)))
base_b, base_m = np.array(base_b), np.array(base_m)
rq = []
for m in ("baloto", "revancha"):
    for label, obs, base in (("super", rqa(rec_ball(data[m]["balls"])), base_b),
                             ("mains(share>=2)", rqa(rec_main(data[m]["mains"])), base_m)):
        for i, stat in enumerate(("recurrence_rate", "determinism", "longest_diagonal")):
            rq.append({"machine": m, "series": label, "stat": stat, "obs": round(float(obs[i]), 5),
                       "fair_median": round(float(np.median(base[:, i])), 5),
                       "fair_2.5": round(float(np.quantile(base[:, i], 0.025)), 5),
                       "fair_97.5": round(float(np.quantile(base[:, i], 0.975)), 5),
                       "p": round(two_sided(obs[i], base[:, i]), 4)})
out["recurrence"] = rq
out["recurrence_n_mc"] = NR

# ------------------------------------------------------------------ 2. NIST SP 800-22 subset
NCOMB = comb(43, 5)  # 962 598
# Elias block extraction: split [0, NCOMB) into blocks whose sizes are the powers of two of
# its binary expansion; a rank in a block of size 2^k yields its k-bit offset.  Conditional
# on the block the offset is uniform, so the bits are i.i.d. fair whatever the lengths.
BLOCKS = []
start = 0
for k in range(NCOMB.bit_length() - 1, -1, -1):
    if NCOMB >> k & 1:
        BLOCKS.append((start, k))
        start += 1 << k


def comb_rank(c):  # combinadic rank of a sorted 0-based 5-subset: uniform on [0, NCOMB)
    return sum(comb(int(v), i + 1) for i, v in enumerate(c))


def elias_bits(mains):
    bits = []
    for c in mains:
        r = comb_rank(c)
        for st, k in reversed(BLOCKS):
            if r >= st:
                off = r - st
                bits.extend((off >> i) & 1 for i in range(k - 1, -1, -1))
                break
    return np.array(bits, dtype=np.int8)


def ball_bits(balls):  # 16 = 2^4: the four bits of (ball - 1) are i.i.d. fair
    return ((balls[:, None] >> np.arange(3, -1, -1)) & 1).astype(np.int8).ravel()


def cyc_counts(bits, m):
    if m == 0:
        return np.array([len(bits)])
    ext = np.concatenate([bits, bits[: m - 1]]) if m > 1 else bits
    win = np.lib.stride_tricks.sliding_window_view(ext, m)
    return np.bincount(win @ (1 << np.arange(m - 1, -1, -1)), minlength=1 << m)


def psi2(bits, m):
    if m <= 0:
        return 0.0
    c = cyc_counts(bits, m).astype(float)
    return (2 ** m) / len(bits) * (c ** 2).sum() - len(bits)


def nist(bits):
    nb = len(bits)
    res = {}
    s = 2.0 * bits.sum() - nb
    res["monobit"] = float(erfc(abs(s) / math.sqrt(2 * nb)))
    M = 32
    nblk = nb // M
    pi = bits[: nblk * M].reshape(nblk, M).mean(axis=1)
    res["block_freq(M=32)"] = float(gammaincc(nblk / 2, 4 * M * ((pi - 0.5) ** 2).sum() / 2))
    p1 = bits.mean()
    V = 1 + np.count_nonzero(bits[1:] != bits[:-1])
    res["runs"] = float(erfc(abs(V - 2 * nb * p1 * (1 - p1)) / (2 * math.sqrt(2 * nb) * p1 * (1 - p1))))
    if nb >= 6272:
        Mb, edges, pis = 128, [4, 5, 6, 7, 8], [0.1174, 0.2430, 0.2493, 0.1752, 0.1027, 0.1124]
    else:
        Mb, edges, pis = 8, [1, 2, 3], [0.2148, 0.3672, 0.2305, 0.1875]
    nblk = nb // Mb
    blk = bits[: nblk * Mb].reshape(nblk, Mb)
    longest = np.zeros(nblk, dtype=int)
    run = np.zeros(nblk, dtype=int)
    for j in range(Mb):
        run = np.where(blk[:, j] == 1, run + 1, 0)
        longest = np.maximum(longest, run)
    cls = np.clip(longest, edges[0], edges[-1] + 1) - edges[0]
    v = np.bincount(cls, minlength=len(pis))
    chi = ((v - nblk * np.array(pis)) ** 2 / (nblk * np.array(pis))).sum()
    res["longest_run"] = float(gammaincc((len(pis) - 1) / 2, chi / 2))
    m = 3
    d1 = psi2(bits, m) - psi2(bits, m - 1)
    d2 = psi2(bits, m) - 2 * psi2(bits, m - 1) + psi2(bits, m - 2)
    res["serial_d1(m=3)"] = float(gammaincc(2 ** (m - 2), d1 / 2))
    res["serial_d2(m=3)"] = float(gammaincc(2 ** (m - 3), d2 / 2))
    m = 2

    def phi(mm):
        c = cyc_counts(bits, mm) / nb
        c = c[c > 0]
        return float((c * np.log(c)).sum())

    apen = phi(m) - phi(m + 1)
    res["approx_entropy(m=2)"] = float(gammaincc(2 ** (m - 1), nb * (math.log(2) - apen)))
    return res


streams = {}
for m in ("baloto", "revancha"):
    b = data[m]["balls"]
    streams[f"{m}:super 4-bit"] = ball_bits(b)
    streams[f"{m}:mains rank (Elias)"] = elias_bits(data[m]["mains"])
    for plane in range(4):
        streams[f"{m}:super bit-plane {plane}"] = ((b >> (3 - plane)) & 1).astype(np.int8)
inter = np.stack([ball_bits(data["baloto"]["balls"]).reshape(n, 4),
                  ball_bits(data["revancha"]["balls"]).reshape(n, 4)], axis=1).ravel()
streams["night: baloto+revancha super, 8 bits"] = inter

# sanity of the encodings on fair machines: monobit bias of the Elias stream
chk = np.concatenate([elias_bits(fair_history(n)[1]) for _ in range(20)])
out["elias_check"] = {"bits": int(len(chk)), "share_of_ones": round(float(chk.mean()), 5),
                      "z": round(float((chk.sum() - len(chk) / 2) / math.sqrt(len(chk) / 4)), 2)}

NN = NMC
nist_rows = []
mc_cache = {}
for name, bits in streams.items():
    obs = nist(bits)
    L = len(bits)
    if L not in mc_cache:
        sims_p = [nist(rng.integers(0, 2, size=L).astype(np.int8)) for _ in range(NN)]
        mc_cache[L] = {k: np.array([s[k] for s in sims_p]) for k in obs}
    for k, p in obs.items():
        pmc = float((np.sum(mc_cache[L][k] <= p) + 1) / (NN + 1))
        nist_rows.append({"stream": name, "bits": L, "test": k, "p_nist": round(p, 4),
                          "p_mc": round(pmc, 4)})
out["nist"] = nist_rows
ps = np.array([r["p_mc"] for r in nist_rows])
out["nist_summary"] = {"tests": len(ps), "below_0.05": int((ps < 0.05).sum()),
                       "expected_below_0.05": round(0.05 * len(ps), 2),
                       "min_p_mc": float(ps.min()), "bonferroni_threshold": 0.05 / len(ps),
                       "min_row": nist_rows[int(ps.argmin())], "n_mc": NN}
ps = np.array([r["p"] for r in pe])
out["pe_summary"] = {"tests": len(ps), "below_0.05": int((ps < 0.05).sum()),
                     "min_p": float(ps.min()), "bonferroni_threshold": 0.05 / len(ps)}
ps = np.array([r["p"] for r in rq])
out["rqa_summary"] = {"tests": len(ps), "below_0.05": int((ps < 0.05).sum()),
                      "min_p": float(ps.min()), "bonferroni_threshold": 0.05 / len(ps)}
json.dump(out, open("results_open_items.json", "w"), indent=1)
for k in ("elias_check", "pe_summary", "rqa_summary", "nist_summary"):
    print(k, out[k])
for r in pe:
    print(r)
for r in rq:
    print(r)
for r in nist_rows:
    print(r)
