"""Lag features for (night, item): everything is computed from rows [0, i) only."""
import numpy as np

FEATURES = ["absence", "prev_gap", "f10", "f50", "f200", "rate_all", "other_absence", "other_f50"]


def _absence_prev(x):
    """x: (i, K) history. returns absence (nights since last seen, i+1 if never) and previous gap (nan if none)."""
    i, K = x.shape
    idx = np.arange(i)[:, None] * np.ones((1, K))
    seen = np.where(x > 0, idx, -1.0)
    last = seen.max(axis=0)
    absence = np.where(last >= 0, i - last, i + 1.0)
    seen2 = seen.copy()
    cols = np.arange(K)
    has = last >= 0
    seen2[last[has].astype(int), cols[has]] = -1.0
    second = seen2.max(axis=0)
    prev = np.where((last >= 0) & (second >= 0), last - second, np.nan)
    return absence, prev


def feats(x, xo):
    """x: this machine's indicator history (i, K); xo: the other machine's (i, K). -> (K, 8) float32"""
    i = x.shape[0]
    a, pg = _absence_prev(x)
    ao, _ = _absence_prev(xo)
    f10 = x[max(0, i - 10):].sum(axis=0)
    f50 = x[max(0, i - 50):].sum(axis=0)
    f200 = x[max(0, i - 200):].sum(axis=0)
    rate = x.mean(axis=0)
    fo50 = xo[max(0, i - 50):].sum(axis=0)
    return np.stack([a, pg, f10, f50, f200, rate, ao, fo50], axis=1).astype(np.float32)


def table(data, kind, lo, hi):
    """Rows for target indices lo..hi-1, both machines. kind: 'xb' or 'xm'.
    returns X (rows, 8), y (rows,), night (rows,), machine (rows,), item (rows,)"""
    Xs, ys, ns, ms, ks = [], [], [], [], []
    names = ("baloto", "revancha")
    for mi, m in enumerate(names):
        x, xo = data[m][kind], data[names[1 - mi]][kind]
        K = x.shape[1]
        for i in range(lo, hi):
            Xs.append(feats(x[:i], xo[:i]))
            ys.append(x[i])
            ns.append(np.full(K, i)); ms.append(np.full(K, mi)); ks.append(np.arange(K))
    return (np.concatenate(Xs), np.concatenate(ys).astype(int), np.concatenate(ns),
            np.concatenate(ms), np.concatenate(ks))
