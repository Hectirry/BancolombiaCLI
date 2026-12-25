#!/usr/bin/env python
"""Researcher M - frozen predictor (physical mechanism and its schedule).
Usage: predict.py <history.json>   -> one JSON object on stdout.
Deterministic, stateless, no parameter files, no randomness: everything is
re-estimated from the history by model.py (config 'eb_full')."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402


def main():
    with open(sys.argv[1]) as f:
        hist = json.load(f)
    out = model.predict(hist, 'eb_full')
    for m in model.MACHINES:
        assert sorted(out[m]['balls']) == list(range(1, 17))
        assert sorted(out[m]['mains']) == list(range(1, 44))
    sys.stdout.write(json.dumps(out) + '\n')


if __name__ == '__main__':
    main()
