"""Walk-forward of Chronos-Bolt (pretrained, zero-shot) on per-ball / per-number series.
usage: wf_chronos.py <model: tiny|small> <series: ind|roll> <start> <end>
Scores for 0-based target index i are built from rows [0, i) only."""
import os, sys, time, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["HF_HOME"] = os.path.join(HERE, "hf")
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import torch
from chronos import BaseChronosPipeline
from common import load, MACHINES, report, shrink_logloss

torch.set_num_threads(2)
torch.manual_seed(0)
model, series, start, end = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
QL = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
WB, WM = 32, 16  # rolling windows (fixed in advance): balls 32 nights (2 expected), mains 16 (1.86 expected)

pipe = BaseChronosPipeline.from_pretrained(f"amazon/chronos-bolt-{model}", device_map="cpu", dtype=torch.float32)
data = load()


def rolling(x, w):
    c = np.cumsum(x, axis=0)
    out = c.copy()
    out[w:] = c[w:] - c[:-w]
    return out[w - 1:]  # only full windows


def contexts(i):
    ctx = []
    for m in MACHINES:
        xb, xm = data[m]["xb"][:i], data[m]["xm"][:i]
        if series == "ind":
            ctx.append(xb.T); ctx.append(xm.T)
        else:
            ctx.append(rolling(xb, WB).T); ctx.append(rolling(xm, WM).T)
    return ctx


SB = {m: {} for m in MACHINES}
SM = {m: {} for m in MACHINES}
t0 = time.time()
for i in range(start, end):
    ctx = contexts(i)
    # one call for all 118 series (list of 1-D tensors; shorter ones are left-padded and masked by the pipeline)
    flat = [torch.tensor(np.ascontiguousarray(row)) for c in ctx for row in c]
    q, _ = pipe.predict_quantiles(flat, prediction_length=1, quantile_levels=QL)
    allq = q[:, 0, :].mean(dim=1).numpy()  # mean of the nine quantiles ~ forecast mean
    outs, pos = [], 0
    for c in ctx:
        outs.append(allq[pos:pos + len(c)]); pos += len(c)
    for mi, m in enumerate(MACHINES):
        SB[m][i] = np.clip(outs[2 * mi], 0, None)
        SM[m][i] = np.clip(outs[2 * mi + 1], 0, None)
    if (i - start) % 100 == 0:
        print(f"  i={i} {time.time()-t0:.1f}s", flush=True)
print(f"total {time.time()-t0:.1f}s for {end-start} nights")
name = f"chronos-bolt-{model}/{series}"
pickle.dump((SB, SM), open(os.path.join(HERE, f"scores_chronos_{model}_{series}.pkl"), "wb"))
report(name, SB, SM, data, splits=(("dev 401-700", range(400, 700)),))
print("shrink (lam: ball LL, main LL) dev:", {k: (round(a, 4), round(b, 4)) for k, (a, b) in shrink_logloss(SB, SM, data, range(400, 700)).items()})
