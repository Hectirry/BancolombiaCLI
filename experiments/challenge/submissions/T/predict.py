#!/usr/bin/env python
"""Researcher T (time and frequency structure) - frozen predictor.

Usage: <python> predict.py <history.json>
Prints {"baloto": {"balls": [16], "mains": [43]}, "revancha": {...}}: full rankings,
most likely first, for the NEXT night's draw on each machine.

Rule (frozen 2026-12-25, config "lhp-W128-K3", chosen on design nights 401-700 and
confirmed once on 701-859): time-local harmonic projection. For every ball / number,
take its 0/1 indicator over the last 128 draws of that machine, find the three strongest
spectral peaks (Hann periodogram, zero-padded x4, periods between 2 and 64 draws),
refit those three sinusoids by least squares on the untapered window, extrapolate one
draw ahead, and rank by the projected value.

Deterministic, stateless, no parameter files, numpy only, a few milliseconds per call.
"""
import json
import sys

import numpy as np

W_FROZEN = 128
K_FROZEN = 3


def lhp_scores(X, W=W_FROZEN, K=K_FROZEN):
    n = X.shape[0]
    W = min(W, n)
    x = X[n - W:].T.astype(float)
    x = x - x.mean(axis=1, keepdims=True)
    pad = 4 * W
    h = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(W) / W)  # periodic Hann
    P = np.abs(np.fft.rfft(x * h, pad, axis=1)) ** 2
    loc = np.zeros(P.shape, dtype=bool)
    loc[:, 1:-1] = (P[:, 1:-1] > P[:, :-2]) & (P[:, 1:-1] >= P[:, 2:])
    loc[:, :8] = False  # periods longer than W/2 are trend, not cycle
    Pm = np.where(loc, P, -1.0)
    idx = np.argsort(-Pm, axis=1, kind="stable")[:, :K]
    f = idx / pad
    tt = np.arange(W)
    ang = 2 * np.pi * f[:, None, :] * tt[None, :, None]
    A = np.concatenate([np.cos(ang), np.sin(ang)], axis=2)
    At = A.transpose(0, 2, 1)
    G = At @ A + 1e-6 * np.eye(2 * K)[None]
    beta = np.linalg.solve(G, At @ x[:, :, None])[:, :, 0]
    an = 2 * np.pi * f * W
    return (np.cos(an) * beta[:, :K] + np.sin(an) * beta[:, K:]).sum(axis=1)


def ranking(score):
    # rounding makes the order robust to last-bit differences between BLAS builds
    return [int(v) for v in np.argsort(-np.round(score, 9), kind="stable") + 1]


def predict(history):
    out = {}
    for m in ("baloto", "revancha"):
        rows = history[m]
        n = len(rows)
        mains = np.array([r["main"] for r in rows], dtype=int)
        sup = np.array([r["super"] for r in rows], dtype=int)
        M = np.zeros((n, 43))
        M[np.arange(n)[:, None], mains - 1] = 1.0
        S = np.zeros((n, 16))
        S[np.arange(n), sup - 1] = 1.0
        out[m] = {"balls": ranking(lhp_scores(S)), "mains": ranking(lhp_scores(M))}
    return out


if __name__ == "__main__":
    with open(sys.argv[1]) as fh:
        history = json.load(fh)
    print(json.dumps(predict(history)))
