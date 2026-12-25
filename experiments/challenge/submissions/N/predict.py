#!/usr/bin/env python
"""Frozen predictor of researcher N: in-context prediction with a small pretrained language model.

usage: <N>/venv/bin/python predict.py <history.json>
prints one JSON object: {"baloto": {"balls": [16], "mains": [43]}, "revancha": {...}}, most likely first.

Frozen choice (rule in PREREG.txt, applied on nights 401-700, see REPORT.md): distilgpt2 for balls and mains.
  balls: the last 200 Super Balotas as number tokens; rank by the next-token probability of ' 1'..' 16'.
  mains: the last 60 draws, each in a fixed pseudo-random order and closed by ' |'; rank by the next-token
         probability of ' 1'..' 43' (the first number of a randomly ordered draw is uniform over the five).
Nothing is fitted to the draws: there is no parameter file derived from any night. The weights under ./hf are
the public pretrained ones. Deterministic, stateless, offline, one core, about 5 s per call.
The chronos / tabpfn functions below are the other candidates of the study, kept so the tables can be
reproduced; they are not called with the frozen choice. If the model cannot be loaded the script says so on
stderr and falls back to the all-time frequency order (never happened in the checks).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[k] = "1"
os.environ["HF_HOME"] = os.path.join(HERE, "hf")
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["TABPFN_MODEL_CACHE_DIR"] = os.path.join(HERE, "tabpfn_cache")
os.environ["TABPFN_ALLOW_CPU_LARGE_DATASET"] = "1"
os.environ["TABPFN_DISABLE_TELEMETRY"] = "1"
sys.path.insert(0, HERE)

import json
import warnings

warnings.filterwarnings("ignore")
import numpy as np

from common import load, MACHINES, ranking

# ---- frozen choice (PREREG.txt rule, dev nights 401-700) -------------------------------------------
BALLS_METHOD = "lm"
MAINS_METHOD = "lm"
# ------------------------------------------------------------------------------------------------------


def chronos_scores(data, model, series):
    import torch
    from chronos import BaseChronosPipeline
    torch.set_num_threads(1)
    torch.manual_seed(0)
    pipe = BaseChronosPipeline.from_pretrained(f"amazon/chronos-bolt-{model}", device_map="cpu", dtype=torch.float32)
    QL = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    WB, WM = 32, 16

    def rolling(x, w):
        c = np.cumsum(x, axis=0)
        out = c.copy()
        out[w:] = c[w:] - c[:-w]
        return out[w - 1:]

    ctx = []
    for m in MACHINES:
        xb, xm = data[m]["xb"], data[m]["xm"]
        if series == "ind":
            ctx += [xb.T, xm.T]
        else:
            ctx += [rolling(xb, WB).T, rolling(xm, WM).T]
    flat = [torch.tensor(np.ascontiguousarray(row)) for c in ctx for row in c]
    q, _ = pipe.predict_quantiles(flat, prediction_length=1, quantile_levels=QL)
    allq = np.clip(q[:, 0, :].mean(dim=1).numpy(), 0, None)
    out, pos = {}, 0
    for m in MACHINES:
        out[m] = (allq[pos:pos + 16], allq[pos + 16:pos + 59])
        pos += 59
    return out


def tabpfn_scores(data, which=("balls", "mains")):
    import torch
    from tabpfn import load_fitted_tabpfn_model
    from features import feats
    torch.set_num_threads(1)
    torch.manual_seed(0)
    out = {m: [None, None] for m in MACHINES}
    for j, (kind, name) in enumerate((("xb", "balls"), ("xm", "mains"))):
        if name not in which:
            continue
        clf = load_fitted_tabpfn_model(os.path.join(HERE, f"tabpfn_{name}.tabpfn_fit"), device="cpu")
        X = np.concatenate([feats(data[m][kind], data[MACHINES[1 - mi]][kind]) for mi, m in enumerate(MACHINES)])
        p = clf.predict_proba(X)[:, list(clf.classes_).index(1)]
        K = 16 if kind == "xb" else 43
        for mi, m in enumerate(MACHINES):
            out[m][j] = p[mi * K:(mi + 1) * K]
    return {m: tuple(v) for m, v in out.items()}


def lm_scores(data, which=("balls", "mains")):
    from wf_lm import LM
    lm = LM(threads=1)
    out = {m: [None, None] for m in MACHINES}
    if "balls" in which:
        pb = lm.balls([np.argmax(data[m]["xb"], axis=1) + 1 for m in MACHINES])
        for mi, m in enumerate(MACHINES):
            out[m][0] = pb[mi]
    if "mains" in which:
        pm = lm.mains([np.array([np.flatnonzero(r) + 1 for r in data[m]["xm"]]) for m in MACHINES], 0)
        for mi, m in enumerate(MACHINES):
            out[m][1] = pm[mi]
    return {m: tuple(v) for m, v in out.items()}


def run(method, data, which):
    if method.startswith("chronos"):
        _, model, series = method.split("-")
        return chronos_scores(data, model, series)
    if method == "tabpfn":
        return tabpfn_scores(data, which)
    if method == "lm":
        return lm_scores(data, which)
    raise ValueError(method)


def fallback(data):
    """All-time frequency order. Used only if a pretrained model fails to load; announced on stderr."""
    return {m: (data[m]["xb"].mean(axis=0), data[m]["xm"].mean(axis=0)) for m in MACHINES}


def main():
    real_stdout = sys.stdout
    sys.stdout = sys.stderr  # nothing but the final JSON may reach stdout
    data = load(sys.argv[1])
    n = data["baloto"]["n"]
    cache = {}
    try:
        which = {}
        which.setdefault(BALLS_METHOD, []).append("balls")
        which.setdefault(MAINS_METHOD, []).append("mains")
        for method, w in which.items():
            cache[method] = run(method, data, tuple(w))
        sb = {m: cache[BALLS_METHOD][m][0] for m in MACHINES}
        sm = {m: cache[MAINS_METHOD][m][1] for m in MACHINES}
    except Exception as e:  # never leave the coordinator without a ranking
        print(f"predict.py: model failed ({e!r}); FALLBACK to all-time frequency order", file=sys.stderr)
        fb = fallback(data)
        sb = {m: fb[m][0] for m in MACHINES}
        sm = {m: fb[m][1] for m in MACHINES}
    out = {}
    for mi, m in enumerate(MACHINES):
        key = n * 2 + mi  # same tie-break key as the walk-forward: target index n (night n+1)
        out[m] = {"balls": ranking(sb[m], key), "mains": ranking(sm[m], key + 7)}
    sys.stdout = real_stdout
    print(json.dumps(out))


if __name__ == "__main__":
    main()
