"""Researcher E — frozen predictor.

usage: <python> predict.py <history.json>
Prints {"baloto": {"balls": [16], "mains": [43]}, "revancha": {...}}: full rankings, most likely
first, for the NEXT night. Deterministic, stateless: reads only params.npz (written by search.py
from the design nights 401-859) next to this file.

The rule: for each machine and target, the mean of the unit-norm weight vectors of the top 1 % of
10 322 / 10 326 mechanically generated rules (every bank column alone with both signs + 10 000 random
sparse linear combinations) by walk-forward skill on design nights 401-859, applied to the
standardised feature bank of lib.py computed from the history given.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib  # noqa: E402


def main():
    data, dates = lib.load(sys.argv[1])
    T = len(dates)
    cal = lib.calendar(dates)
    bank, _ = lib.build_bank(data, cal, rows=np.array([T]))      # the prediction row only
    params = np.load(os.path.join(HERE, "params.npz"))
    out = {}
    for mch in lib.MACHINES:
        out[mch] = {}
        for target, K in (("balls", lib.KB), ("mains", lib.KM)):
            Z = bank[mch][target][0]                             # [K, ncol]
            w = params[f"{mch}_{target}"]
            s = Z.astype(np.float64) @ w.astype(np.float64)
            # deterministic tie-break, independent of the outcome
            s = s + np.random.default_rng(1000 * T + K).random(K) * 1e-9
            order = np.argsort(-s, kind="stable")
            out[mch][target] = [int(i) + 1 for i in order]
    print(json.dumps(out))


if __name__ == "__main__":
    main()
