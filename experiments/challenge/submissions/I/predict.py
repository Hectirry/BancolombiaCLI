"""Researcher I — frozen predictor (information theory / symbolic dynamics).

Usage: <python> predict.py <history.json>
Prints {"baloto": {"balls": [16], "mains": [43]}, "revancha": {...}}: full rankings, most
likely first, for the next night.

What it does: a Bayesian mixture (uniform prior, weights = exp(-cumulative log loss), no
tuned parameter) of universal sequential predictors, all re-run from scratch on the history
given (stateless, deterministic, no parameter file, about 1.5 s):
  balls : order-0 KT, PPM-C order 3 with escape and exclusion, an LZ78 parsing-tree
          predictor, context-tree weighting on the ball's parity (depth 8), on its quartile
          (depth 4), on the interleaved quartiles of both machines (depth 4), on the joint
          (own, other) ball of the previous night, and a pooled binary context tree (depth 8)
          over the sixteen ball-indicator series;
  mains : shrunk frequency, and pooled binary context trees over the 43 indicator series
          with (a) the number's own last 8 nights, (b) its last 3 nights on both machines,
          (c) how many numbers of its decade came out on each of the last 3 nights.
The ranking is by mixture probability (the Bayes action for a hit objective).
"""
import json
import sys

from common import (load, ball_experts, bayes_mixture, main_experts, main_mixture,
                    BALL_EXPERTS, MAIN_EXPERTS, ranking)


def main(path):
    data = load(path)
    out = {}
    for m, o in (("baloto", "revancha"), ("revancha", "baloto")):
        y = data[m]["balls"]
        P, _ = ball_experts(y, data[o]["balls"])
        mix, _ = bayes_mixture(P, y, BALL_EXPERTS)
        X = data[m]["X"]
        Pm, _ = main_experts(X, data[o]["X"])
        mixm, _ = main_mixture(Pm, X, MAIN_EXPERTS)
        out[m] = {"balls": ranking(mix[-1]), "mains": ranking(mixm[-1])}
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1])
