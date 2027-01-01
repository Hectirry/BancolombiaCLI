"""Monte Carlo p-values of every scan statistic: real vs fair-machine histories on the same dates."""
import glob
import json

import numpy as np

real = json.load(open("results/real.json"))
rows = []
for f in sorted(glob.glob("results/mc_*.json")):
    rows += json.load(open(f))
R = len(rows)
print(f"{R} fair histories")
out = {}
for k, v in real["stats"].items():
    mc = np.array([r[k] for r in rows])
    p = (1 + (mc >= v - 1e-12).sum()) / (R + 1)
    out[k] = dict(real=v, mc_median=float(np.median(mc)), mc_95=float(np.quantile(mc, 0.95)), p=float(p))
json.dump(out, open("results/pvals.json", "w"), indent=1)
head = [k for k in out if k.count("/") == 1]
print(f"{'statistic':34s} {'real':>9s} {'fair med':>9s} {'fair 95%':>9s} {'p':>7s}")
for k in out:
    o = out[k]
    mark = "" if k in head else "   (sub)"
    print(f"{k:34s} {o['real']:9.4f} {o['mc_median']:9.4f} {o['mc_95']:9.4f} {o['p']:7.3f}{mark}")
ps = sorted((out[k]["p"], k) for k in out)
print("smallest p overall:", ps[:6])
print("number of statistics:", len(out), "headline:", len(head))
print(json.dumps({k: v for k, v in real["detail"].items() if k not in ("series_names",) and k != "sum"}, indent=0)[:1500])
d = real["detail"]["sum"]
names = real["detail"]["series_names"]
print("sum: strongest acf", names[118 + d["acf_series"]], "lag", d["acf_lag"], "r", d["acf_r"],
      "| strongest periodogram", names[118 + d["pg_series"]], "period", d["pg_period"])
print("LB Q20 per series:", [(names[118 + i], round(q, 1)) for i, q in enumerate(d["Q"])])
for key in ("stft", "cwt", "chirp"):
    print(key, names[real["detail"][key]["series"]], real["detail"][key])
print("cal ls", names[real["detail"]["cal"]["ls"]["series"]], real["detail"]["cal"]["ls"],
      "| named", names[real["detail"]["cal"]["named"]["series"]], real["detail"]["cal"]["named"])
print("cross", real["detail"]["cross"])
