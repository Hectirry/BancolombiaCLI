"""Shared helpers for researcher T (time and frequency structure)."""
import json
from datetime import date

import numpy as np

MACHINES = ("baloto", "revancha")


def load(path):
    d = json.load(open(path))
    hist = {}
    for m in MACHINES:
        mains = np.array([x["main"] for x in d[m]], dtype=int)
        sup = np.array([x["super"] for x in d[m]], dtype=int)
        hist[m] = (mains, sup)
    dates = [date.fromisoformat(x["date"]) for x in d["baloto"]]
    return hist, dates


def indicators(mains, sup):
    n = len(sup)
    M = np.zeros((n, 43))
    M[np.arange(n)[:, None], mains - 1] = 1.0
    S = np.zeros((n, 16))
    S[np.arange(n), sup - 1] = 1.0
    return M, S


def fair_machine(n, rng):
    mains = np.argsort(rng.random((n, 43)), axis=1)[:, :5] + 1
    mains.sort(axis=1)
    sup = rng.integers(1, 17, size=n)
    return mains, sup


def fair_history(n, rng):
    return {m: fair_machine(n, rng) for m in MACHINES}


def summaries(mains, sup):
    """Per-draw summaries of the Korean 'sum series' study: (5, n)."""
    return np.vstack([
        mains.sum(axis=1),
        mains.max(axis=1) - mains.min(axis=1),
        (mains % 2 == 1).sum(axis=1),
        (mains <= 21).sum(axis=1),
        sup,
    ]).astype(float)


SUMMARY_NAMES = ["sum", "amplitude", "odd", "low(<=21)", "super"]
