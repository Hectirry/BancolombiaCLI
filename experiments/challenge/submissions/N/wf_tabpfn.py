"""Walk-forward of TabPFN v2 (open weights; v2.5+ are licence-gated) on lag features.
Context = 2000 rows sampled (fixed seed) from all rows of nights [200, block start), both machines pooled;
refit every 25 nights; n_estimators=2. All fixed in advance.
usage: wf_tabpfn.py <start> <end>"""
import os, sys, time, pickle, warnings
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["HF_HOME"] = os.path.join(HERE, "hf")
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TABPFN_MODEL_CACHE_DIR"] = os.path.join(HERE, "tabpfn_cache")
os.environ["TABPFN_ALLOW_CPU_LARGE_DATASET"] = "1"
warnings.filterwarnings("ignore")
import numpy as np
import torch
from tabpfn import TabPFNClassifier
from tabpfn.constants import ModelVersion
from common import load, MACHINES, report, shrink_logloss
from features import table

torch.set_num_threads(2)
start, end = int(sys.argv[1]), int(sys.argv[2])
CTX, BLOCK, NEST, FIRST = 2000, 25, 2, 200
data = load()
SB = {m: {} for m in MACHINES}
SM = {m: {} for m in MACHINES}
t0 = time.time()
full = {k: table(data, k, FIRST, end) for k in ("xb", "xm")}
print(f"features built {time.time()-t0:.1f}s", {k: v[0].shape for k, v in full.items()}, flush=True)
for b0 in range(start, end, BLOCK):
    b1 = min(end, b0 + BLOCK)
    for kind, S in (("xb", SB), ("xm", SM)):
        X, y, night, mach, item = full[kind]
        past = np.flatnonzero(night < b0)
        rng = np.random.default_rng(b0)
        sel = rng.choice(past, size=min(CTX, len(past)), replace=False)
        test = np.flatnonzero((night >= b0) & (night < b1))
        clf = TabPFNClassifier.create_default_for_version(ModelVersion.V2, n_estimators=NEST, device="cpu",
                                                          random_state=0, ignore_pretraining_limits=True)
        clf.fit(X[sel], y[sel])
        p = clf.predict_proba(X[test])[:, list(clf.classes_).index(1)]
        K = 16 if kind == "xb" else 43
        for mi, m in enumerate(MACHINES):
            for i in range(b0, b1):
                rows = test[(night[test] == i) & (mach[test] == mi)]
                v = np.zeros(K)
                v[item[rows]] = p[np.searchsorted(test, rows)]
                S[m][i] = v
    print(f"  block {b0}-{b1} {time.time()-t0:.1f}s", flush=True)
pickle.dump((SB, SM), open(os.path.join(HERE, "scores_tabpfn.pkl"), "wb"))
report("tabpfn-v2/lag8", SB, SM, data, splits=(("dev 401-700", range(400, 700)),))
print("shrink (lam: ball LL, main LL) dev:", {k: (round(a, 4), round(b, 4)) for k, (a, b) in shrink_logloss(SB, SM, data, range(400, 700)).items()})
