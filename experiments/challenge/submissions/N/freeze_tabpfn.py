"""Freeze the TabPFN context from the design nights (rows of nights 201..859 only), same recipe as the
walk-forward (2000 random rows, both machines pooled, 2 estimators), and store the fitted state with its
key-value cache so that predict.py only has to push the next night's 118 rows through the network."""
import os, sys, time, warnings
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["HF_HOME"] = os.path.join(HERE, "hf")
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TABPFN_MODEL_CACHE_DIR"] = os.path.join(HERE, "tabpfn_cache")
os.environ["TABPFN_ALLOW_CPU_LARGE_DATASET"] = "1"
warnings.filterwarnings("ignore")
import numpy as np
import torch
from tabpfn import TabPFNClassifier, save_fitted_tabpfn_model
from tabpfn.constants import ModelVersion
from common import load
from features import table

torch.set_num_threads(2)
CTX, NEST, FIRST, END = 2000, 2, 200, 859
data = load()
assert data["baloto"]["n"] == END
for kind, name in (("xb", "balls"), ("xm", "mains")):
    t0 = time.time()
    X, y, night, mach, item = table(data, kind, FIRST, END)
    sel = np.random.default_rng(END).choice(len(y), size=CTX, replace=False)
    clf = TabPFNClassifier.create_default_for_version(ModelVersion.V2, n_estimators=NEST, device="cpu", random_state=0,
                                                      ignore_pretraining_limits=True, fit_mode="fit_with_cache")
    clf.fit(X[sel], y[sel])
    np.savez(os.path.join(HERE, f"tabpfn_context_{name}.npz"), X=X[sel], y=y[sel])
    p = clf.predict_proba(X[:59])[:, 1]
    save_fitted_tabpfn_model(clf, os.path.join(HERE, f"tabpfn_{name}.tabpfn_fit"))
    print(name, "positives in context", int(y[sel].sum()), "fit+save", round(time.time() - t0, 1), "s", np.round(p[:5], 4))
