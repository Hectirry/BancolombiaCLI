"""All time/frequency scans of researcher T, as one function of a history.

Every statistic is a maximum (or a sum) over a whole scan, so that the fair-machine
Monte Carlo of the same statistic is already corrected for everything scanned in it.
Usage: python scan.py real            -> results/real.json
       python scan.py mc <seed> <reps> -> results/mc_<seed>.json
"""
import json
import sys
import time

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy import signal

from common import MACHINES, SUMMARY_NAMES, fair_history, indicators, load, summaries

DESIGN = "/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json"
OUT = "/tmp/claude-0/s/310785808759/scratchpad/challenge/T/results"

FAMILIES = ["B-ball", "B-main", "R-ball", "R-main"]
FAM_SLICES = [slice(0, 16), slice(16, 59), slice(59, 75), slice(75, 118)]


def series_matrix(hist):
    """118 standardised indicator series (fair variance, sample mean removed)."""
    rows, names = [], []
    for m in MACHINES:
        M, S = indicators(*hist[m])
        ps, pm = 1 / 16, 5 / 43
        rows.append(((S - S.mean(0)) / np.sqrt(ps * (1 - ps))).T)
        rows.append(((M - M.mean(0)) / np.sqrt(pm * (1 - pm))).T)
        names += [f"{m[0].upper()}-ball{k + 1}" for k in range(16)]
        names += [f"{m[0].upper()}-main{k + 1}" for k in range(43)]
    return np.vstack(rows), names


def summary_matrix(hist):
    rows, names = [], []
    for m in MACHINES:
        s = summaries(*hist[m])
        s = (s - s.mean(1, keepdims=True)) / s.std(1, keepdims=True)
        rows.append(s)
        names += [f"{m[0].upper()}-{k}" for k in SUMMARY_NAMES]
    return np.vstack(rows), names


# ---------------------------------------------------------------- A1: short-time Fourier
STFT_W = (32, 64, 128, 256)


def stft_scan(Z):
    out = {}
    best = (-1.0, None)
    per_series = np.zeros(Z.shape[0])
    for W in STFT_W:
        hop = W // 4
        win = sliding_window_view(Z, W, axis=1)[:, ::hop]  # (S, nw, W)
        win = win - win.mean(axis=2, keepdims=True)
        h = signal.get_window("hann", W, fftbins=True)
        P = np.abs(np.fft.rfft(win * h, axis=2)) ** 2 / (h ** 2).sum()
        P = P[:, :, 2:]  # drop DC and its Hann neighbour
        per_series = np.maximum(per_series, P.max(axis=(1, 2)))
        for fam, sl in zip(FAMILIES, FAM_SLICES):
            out[f"stft/{fam}/W{W}"] = float(P[sl].max())
        mx = P.max()
        if mx > best[0]:
            i, j, k = np.unravel_index(P.argmax(), P.shape)
            best = (float(mx), dict(series=int(i), W=W, start=int(j * hop), period=float(W / (k + 2))))
    out["stft/max"] = best[0]
    out["stft/diffuse"] = float(per_series.mean())
    for fam, sl in zip(FAMILIES, FAM_SLICES):
        out[f"stft/{fam}"] = max(out[f"stft/{fam}/W{W}"] for W in STFT_W)
    return out, best[1]


# ---------------------------------------------------------------- A2: Morlet wavelet (Torrence & Compo)
W0 = 6.0
FOURIER_FACTOR = 4 * np.pi / (W0 + np.sqrt(2 + W0 ** 2))  # period = factor * scale
PERIODS = 2.2 * 2 ** (np.arange(0, 53) / 8.0)  # 2.2 .. 199 draws
SCALES = PERIODS / FOURIER_FACTOR
_cwt_cache = {}


def _daughters(n):
    if n not in _cwt_cache:
        npad = 1 << int(np.ceil(np.log2(n)) + 1)
        omega = 2 * np.pi * np.fft.fftfreq(npad)
        D = np.zeros((len(SCALES), npad), dtype=np.complex64)
        for i, s in enumerate(SCALES):
            norm = np.sqrt(2 * np.pi * s) * np.pi ** -0.25
            D[i] = norm * np.exp(-0.5 * (s * omega - W0) ** 2) * (omega > 0)
        t = np.arange(n)
        edge = np.minimum(t, n - 1 - t)
        coi_ok = edge[None, :] >= (np.sqrt(2) * SCALES)[:, None]  # outside the cone of influence
        _cwt_cache[n] = (npad, D, coi_ok)
    return _cwt_cache[n]


def cwt_power(Z):
    """|W|^2 with E = 1 for unit-variance white noise; shape (S, scales, n)."""
    n = Z.shape[1]
    npad, D, coi_ok = _daughters(n)
    F = np.fft.fft(Z, npad, axis=1).astype(np.complex64)
    Wt = np.fft.ifft(F[:, None, :] * D[None, :, :], axis=2)[:, :, :n]
    return (Wt.real ** 2 + Wt.imag ** 2), coi_ok


def cwt_scan(Z):
    out = {}
    P, ok = cwt_power(Z)
    P = np.where(ok[None], P, 0.0)
    for fam, sl in zip(FAMILIES, FAM_SLICES):
        out[f"cwt/{fam}"] = float(P[sl].max())
    out["cwt/max"] = float(P.max())
    out["cwt/diffuse"] = float(P.max(axis=(1, 2)).mean())
    # time-averaged (global wavelet) spectrum is the plain periodogram smoothed: skipped, registry has it
    i, j, k = np.unravel_index(P.argmax(), P.shape)
    return out, dict(series=int(i), period=float(PERIODS[j]), t=int(k))


# ---------------------------------------------------------------- E: linear chirps (drifting frequency)
def chirp_scan(Z):
    n = Z.shape[1]
    t = np.arange(n) - (n - 1) / 2
    drifts = np.arange(-43, 44) * (2.0 / n)  # total drift over the record, cycles/draw, +-0.1
    best = (-1.0, None)
    fam_max = {fam: 0.0 for fam in FAMILIES}
    plain = 0.0
    for d in drifts:
        c = d / n
        ph = np.exp(-1j * np.pi * c * t ** 2)
        P = np.abs(np.fft.fft(Z * ph, 1024, axis=1)) ** 2 / n
        P[:, 0] = 0
        for fam, sl in zip(FAMILIES, FAM_SLICES):
            fam_max[fam] = max(fam_max[fam], float(P[sl].max()))
        if d == 0:
            plain = float(P.max())
        mx = P.max()
        if mx > best[0]:
            i, k = np.unravel_index(P.argmax(), P.shape)
            best = (float(mx), dict(series=int(i), drift=float(d), bin=int(k)))
    out = {f"chirp/{fam}": v for fam, v in fam_max.items()}
    out["chirp/max"] = best[0]
    out["chirp/plain-periodogram"] = plain
    return out, best[1]


# ---------------------------------------------------------------- B: summary series
def summary_scan(Y):
    out = {}
    S, n = Y.shape
    lags = np.arange(1, 21)
    R = np.array([[(y[:-k] * y[k:]).sum() / (y * y).sum() for k in lags] for y in Y])
    out["sum/acf-max"] = float(np.abs(R).max())
    Q = n * (n + 2) * (R ** 2 / (n - lags)[None, :]).sum(axis=1)
    out["sum/ljung-box-max"] = float(Q.max())
    I = np.abs(np.fft.rfft(Y, axis=1)) ** 2 / n
    I = I[:, 1:]
    out["sum/periodogram-max"] = float(I.max())
    g = I.max(axis=1) / I.sum(axis=1)
    out["sum/fisher-g-max"] = float(g.max())
    for s in range(S):
        out[f"sum/acf/{s}"] = float(np.abs(R[s]).max())
        out[f"sum/lb/{s}"] = float(Q[s])
        out[f"sum/pgram/{s}"] = float(I[s].max())
    i, k = np.unravel_index(np.abs(R).argmax(), R.shape)
    a, b = np.unravel_index(I.argmax(), I.shape)
    detail = dict(acf_series=int(i), acf_lag=int(lags[k]), acf_r=float(R[i, k]),
                  pg_series=int(a), pg_period=float(n / (b + 1)), R=R.tolist(), Q=Q.tolist())
    return out, detail


# ---------------------------------------------------------------- C: Baloto x Revancha
def cross_scan(Z, Y, hist):
    out = {}
    n = Y.shape[1]
    # summaries: lagged cross-correlation, lags -20..20
    best = (0.0, None)
    for s in range(5):
        a, b = Y[s], Y[5 + s]
        for L in range(-20, 21):
            r = (a[max(0, -L):n - max(0, L)] * b[max(0, L):n - max(0, -L)]).sum() / n
            if abs(r) > abs(best[0]):
                best = (float(r), dict(summary=s, lag=L))
    out["cross/xcorr-max"] = abs(best[0])
    # coherence of the summaries and of the 59 twin indicator series (Welch, 128)
    f, C = signal.coherence(Y[:5], Y[5:], nperseg=128, noverlap=64, axis=1)
    out["cross/coh-summaries"] = float(C[:, 1:].max())
    f, C2 = signal.coherence(Z[:59], Z[59:], nperseg=128, noverlap=64, axis=1)
    out["cross/coh-indicators"] = float(C2[:, 1:].max())
    i, k = np.unravel_index(C2[:, 1:].argmax(), C2[:, 1:].shape)
    # lagged 16x16 contingency of the two Super Balotas, lags +-1, +-2
    sb, sr = hist["baloto"][1], hist["revancha"][1]
    chi = []
    for L in (-2, -1, 1, 2):
        a = sb[max(0, -L):n - max(0, L)]
        b = sr[max(0, L):n - max(0, -L)]
        T = np.zeros((16, 16))
        np.add.at(T, (a - 1, b - 1), 1)
        E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / T.sum()
        chi.append(float(((T - E) ** 2 / E).sum()))
    out["cross/lagged-chi2-max"] = max(chi)
    return out, dict(xcorr=best, coh_ind=dict(pair=int(i), period=float(1 / f[k + 1])), chi=chi)


# ---------------------------------------------------------------- D: calendar, in real time
NAMED_PERIODS = [7.0, 14.0, 29.530589, 30.436875, 91.310625, 182.62125, 365.2425]
_ls_cache = {}


def _ls_basis(days, periods):
    key = (len(days), len(periods), float(periods[0]))
    if key not in _ls_cache:
        t = np.asarray(days, float)
        U1, U2 = [], []
        one = np.ones_like(t) / np.sqrt(len(t))
        for p in periods:
            c = np.cos(2 * np.pi * t / p)
            s = np.sin(2 * np.pi * t / p)
            c = c - (c @ one) * one
            c /= np.linalg.norm(c)
            s = s - (s @ one) * one - (s @ c) * c
            ns = np.linalg.norm(s)
            s = s / ns if ns > 1e-9 else s * 0
            U1.append(c)
            U2.append(s)
        _ls_cache[key] = (np.array(U1), np.array(U2))
    return _ls_cache[key]


def contingency_chi2(cat, ncat, ind):
    """cat: (n,) category per night; ind: (n, K) 0/1 indicator matrix -> chi2 of K x ncat table."""
    T = np.zeros((ncat, ind.shape[1]))
    np.add.at(T, cat, ind)
    T = T[T.sum(1) > 0]
    E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / T.sum()
    return float(((T - E) ** 2 / E).sum())


def calendar_scan(Z, Y, hist, cal):
    out = {}
    days, wd, month = cal
    for m in MACHINES:
        M, S = indicators(*hist[m])
        out[f"cal/weekday-ball/{m}"] = contingency_chi2(wd, 3, S)
        out[f"cal/weekday-main/{m}"] = contingency_chi2(wd, 3, M)
        out[f"cal/month-ball/{m}"] = contingency_chi2(month, 12, S)
        out[f"cal/month-main/{m}"] = contingency_chi2(month, 12, M)
    X = np.vstack([Z, Y])  # 128 series
    T = days[-1] - days[0]
    grid = 1.0 / (np.arange(2, int(2 * T / 6.9)) / (2.0 * T))  # periods T .. 6.9 days, oversampled x2
    U1, U2 = _ls_basis(days, grid)
    P = ((X @ U1.T) ** 2 + (X @ U2.T) ** 2) / 2
    out["cal/lomb-scargle-max"] = float(P.max())
    out["cal/lomb-scargle-indicators"] = float(P[:118].max())
    out["cal/lomb-scargle-summaries"] = float(P[118:].max())
    i, k = np.unravel_index(P.argmax(), P.shape)
    V1, V2 = _ls_basis(days, np.array(NAMED_PERIODS))
    Pn = ((X @ V1.T) ** 2 + (X @ V2.T) ** 2) / 2
    out["cal/named-periods-max"] = float(Pn.max())
    a, b = np.unravel_index(Pn.argmax(), Pn.shape)
    for j, p in enumerate(NAMED_PERIODS):
        out[f"cal/named/{p:.2f}d"] = float(Pn[:, j].max())
    return out, dict(ls=dict(series=int(i), period_days=float(grid[k])),
                     named=dict(series=int(a), period_days=NAMED_PERIODS[b]))


def calendar(dates):
    days = np.array([(d - dates[0]).days for d in dates], float)
    wmap = {0: 0, 2: 1, 5: 2}
    wd = np.array([wmap[d.weekday()] for d in dates])
    month = np.array([d.month - 1 for d in dates])
    return days, wd, month


def all_stats(hist, cal, detail=False):
    Z, zn = series_matrix(hist)
    Y, yn = summary_matrix(hist)
    out, det = {}, {}
    for name, fn, args in (
        ("stft", stft_scan, (Z,)), ("cwt", cwt_scan, (Z,)), ("chirp", chirp_scan, (Z,)),
        ("sum", summary_scan, (Y,)), ("cross", cross_scan, (Z, Y, hist)),
        ("cal", calendar_scan, (Z, Y, hist, cal)),
    ):
        o, d = fn(*args)
        out.update(o)
        det[name] = d
    if detail:
        det["series_names"] = zn + yn
        return out, det
    return out


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    hist, dates = load(DESIGN)
    cal = calendar(dates)
    n = len(dates)
    if sys.argv[1] == "real":
        t0 = time.time()
        out, det = all_stats(hist, cal, detail=True)
        json.dump(dict(stats=out, detail=det), open(f"{OUT}/real.json", "w"), indent=1)
        print(f"real done in {time.time() - t0:.1f}s")
        for k, v in out.items():
            if k.count("/") == 1:
                print(f"{k:35s} {v:9.4f}")
    else:
        seed, reps = int(sys.argv[2]), int(sys.argv[3])
        rng = np.random.default_rng(seed)
        rows = []
        t0 = time.time()
        for r in range(reps):
            rows.append(all_stats(fair_history(n, rng), cal))
            if r % 20 == 0:
                json.dump(rows, open(f"{OUT}/mc_{seed}.json", "w"))
                print(r, f"{time.time() - t0:.0f}s", flush=True)
        json.dump(rows, open(f"{OUT}/mc_{seed}.json", "w"))
        print("done", f"{time.time() - t0:.0f}s")
