"""Does predict.py, given nights 1..i, reproduce the walk-forward ranking for night i+1 stored in the pickles?
Also: determinism (two calls, identical output) and wall time on one core.
usage: check_predict.py <balls pickle> <mains pickle>"""
import os, sys, json, pickle, subprocess, time, tempfile
import numpy as np
from common import MACHINES, ranking, DESIGN

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "venv", "bin", "python")
d = json.load(open(DESIGN))
SBp = pickle.load(open(os.path.join(HERE, sys.argv[1]), "rb"))[0]
SMp = pickle.load(open(os.path.join(HERE, sys.argv[2]), "rb"))[1]


def call(i):
    with tempfile.NamedTemporaryFile("w", suffix=".json", dir=HERE, delete=False) as f:
        json.dump({m: d[m][:i] for m in MACHINES}, f)
        path = f.name
    t = time.time()
    r = subprocess.run(["taskset", "-c", "0", PY, os.path.join(HERE, "predict.py"), path], capture_output=True, text=True)
    dt = time.time() - t
    os.unlink(path)
    if "FALLBACK" in r.stderr:
        print("!! fallback used:", r.stderr[-300:])
    return json.loads(r.stdout), dt, r.stdout


for i in (450, 600, 700, 800, 858):
    out, dt, raw = call(i)
    line = [f"i={i} ({dt:.1f}s)"]
    for mi, m in enumerate(MACHINES):
        key = i * 2 + mi
        wb, wm = ranking(SBp[m][i], key), ranking(SMp[m][i], key + 7)
        line.append(f"{m}: balls top2 {'same' if out[m]['balls'][:2] == wb[:2] else 'DIFF'}, full {'same' if out[m]['balls'] == wb else 'diff'}; "
                    f"mains top5 {'same' if out[m]['mains'][:5] == wm[:5] else 'DIFF'}, full {'same' if out[m]['mains'] == wm else 'diff'}")
        assert sorted(out[m]["balls"]) == list(range(1, 17)) and sorted(out[m]["mains"]) == list(range(1, 44))
    print("  ".join(line))
out, dt, raw1 = call(859)
_, dt2, raw2 = call(859)
print(f"full design history (the first lockbox call): {dt:.1f}s and {dt2:.1f}s on one core; deterministic: {raw1 == raw2}")
print(raw1[:400])
