"""Predictors of researcher T. Every function scores the NEXT draw from past draws only.

X is an (n, S) 0/1 indicator matrix of the past (S = 16 balls or 43 numbers), oldest first.
A higher score means "ranked earlier".
"""
import numpy as np
from scipy import signal


def lhp_scores(X, W, K):
    """Time-local harmonic projection: the K strongest spectral peaks of the last W draws
    (Hann periodogram, zero-padded x4, periods 2..W/2), refitted by least squares on the
    untapered window and extrapolated one step ahead."""
    n = X.shape[0]
    W = min(W, n)
    x = X[n - W:].T.astype(float)
    x = x - x.mean(axis=1, keepdims=True)
    pad = 4 * W
    h = signal.get_window("hann", W, fftbins=True)
    P = np.abs(np.fft.rfft(x * h, pad, axis=1)) ** 2
    loc = np.zeros(P.shape, dtype=bool)
    loc[:, 1:-1] = (P[:, 1:-1] > P[:, :-2]) & (P[:, 1:-1] >= P[:, 2:])
    loc[:, :8] = False  # periods longer than W/2 are trend, not cycle
    Pm = np.where(loc, P, -1.0)
    idx = np.argsort(-Pm, axis=1, kind="stable")[:, :K]
    f = idx / pad
    tt = np.arange(W)
    ang = 2 * np.pi * f[:, None, :] * tt[None, :, None]
    A = np.concatenate([np.cos(ang), np.sin(ang)], axis=2)  # (S, W, 2K)
    At = A.transpose(0, 2, 1)
    G = At @ A + 1e-6 * np.eye(2 * K)[None]
    beta = np.linalg.solve(G, At @ x[:, :, None])[:, :, 0]
    an = 2 * np.pi * f * W
    return (np.cos(an) * beta[:, :K] + np.sin(an) * beta[:, K:]).sum(axis=1)


def ar_scores(X, p_fair, order):
    """Pooled autoregression: one coefficient vector for all S exchangeable series,
    least squares on every past draw, predicted indicator for the next draw."""
    Z = X.astype(float) - p_fair
    n, S = Z.shape
    Y = Z[order:].reshape(-1)
    F = np.stack([Z[order - k:n - k] for k in range(1, order + 1)], axis=2).reshape(-1, order)
    coef = np.linalg.lstsq(F, Y, rcond=None)[0]
    now = np.stack([Z[n - k] for k in range(1, order + 1)], axis=1)
    return now @ coef


def ar_next(y, order=20):
    """AR(order) one-step forecast of a zero-mean scalar series (the 'sum series' test as a rule)."""
    n = len(y)
    F = np.stack([y[order - k:n - k] for k in range(1, order + 1)], axis=1)
    coef = np.linalg.lstsq(F, y[order:], rcond=None)[0]
    return float(y[n - order:][::-1] @ coef)


def tilt_scores(mains, sup):
    """Korean sum-series rule: AR(20) forecast of the sum of the mains (fair mean 110) tilts the
    numbers high or low; AR(20) forecast of the Super Balota as a number tilts the balls."""
    dm = ar_next(mains.sum(axis=1) - 110.0)
    db = ar_next(sup - 8.5)
    return db * (np.arange(1, 17) - 8.5), dm * (np.arange(1, 44) - 22.0)


def zs(v):
    s = v.std()
    return (v - v.mean()) / s if s > 0 else v * 0.0


def ranking(score):
    """Full ranking 1..S, most likely first; stable on ties (lower label first)."""
    return (np.argsort(-score, kind="stable") + 1).tolist()


CONFIGS = {
    "lhp-W64-K1": ("lhp", 64, 1), "lhp-W64-K3": ("lhp", 64, 3),
    "lhp-W128-K1": ("lhp", 128, 1), "lhp-W128-K3": ("lhp", 128, 3),
    "lhp-W256-K1": ("lhp", 256, 1), "lhp-W256-K3": ("lhp", 256, 3),
    "ar-5": ("ar", 5), "ar-20": ("ar", 20),
    "sum-tilt": ("tilt",),
}


def scores(cfg, mains, sup):
    """(ball scores[16], main scores[43]) for the next draw of one machine."""
    n = len(sup)
    M = np.zeros((n, 43))
    M[np.arange(n)[:, None], mains - 1] = 1.0
    S = np.zeros((n, 16))
    S[np.arange(n), sup - 1] = 1.0
    c = CONFIGS[cfg]
    if c[0] == "lhp":
        return lhp_scores(S, c[1], c[2]), lhp_scores(M, c[1], c[2])
    if c[0] == "ar":
        return ar_scores(S, 1 / 16, c[1]), ar_scores(M, 5 / 43, c[1])
    if c[0] == "tilt":
        return tilt_scores(mains, sup)
    raise ValueError(cfg)
