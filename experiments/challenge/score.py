"""
Scores one frozen predictor of the blind challenge on the lockbox nights.

The predictor is called once per lockbox night with a history file that holds
the nights before it only, so it cannot see what it is scored on. It prints a
full ranking of the 16 balls and of the 43 numbers for each machine.

Metrics, per machine and pooled, each with its exact chance value:
  top2    the drawn ball is among the first two of the ranking   (2/16 a draw)
  brank   rank of the drawn ball                                 (mean 8.5, variance 21.25)
  top5    how many of the first five numbers were drawn          (25/43 a draw)
  mrank   mean rank of the five drawn numbers                    (mean 22, variance 27.87)
z is signed so that positive is better than chance.

  python3 -I score.py <name> <interpreter> <predict.py> <all.json> <out.json> [start=859] [jobs=4]
"""

import json
import math
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

BALLS, MAINS, PICK = 16, 43, 5
VAR_TOP2 = (2 / BALLS) * (1 - 2 / BALLS)
VAR_BRANK = (BALLS ** 2 - 1) / 12
MEAN_TOP5 = PICK * PICK / MAINS
VAR_TOP5 = PICK * (PICK / MAINS) * (1 - PICK / MAINS) * (MAINS - PICK) / (MAINS - 1)
VAR_MRANK = (MAINS ** 2 - 1) / 12 / PICK * (MAINS - PICK) / (MAINS - 1)


def main():
    name, interpreter, script, data_path, out_path = sys.argv[1:6]
    script = os.path.abspath(script)
    start = int(sys.argv[6]) if len(sys.argv) > 6 else 859
    jobs = int(sys.argv[7]) if len(sys.argv) > 7 else 4
    data = json.load(open(data_path))
    nights = len(data["baloto"])
    work = tempfile.mkdtemp(prefix="challenge-")

    def one(t):
        path = os.path.join(work, f"history-{t}.json")
        json.dump({g: data[g][:t] for g in ("baloto", "revancha")}, open(path, "w"))
        begun = time.time()
        try:
            run = subprocess.run([interpreter, script, path], capture_output=True, text=True, timeout=120,
                                 cwd=os.path.dirname(script))
            lines = [line for line in run.stdout.strip().splitlines() if line.strip().startswith("{")]
            assert lines, "no JSON printed; stderr: " + run.stderr.strip()[-200:]
            pick = json.loads(lines[-1])
            for g in ("baloto", "revancha"):
                assert sorted(pick[g]["balls"]) == list(range(1, BALLS + 1)), "balls must rank 1..16"
                assert sorted(pick[g]["mains"]) == list(range(1, MAINS + 1)), "mains must rank 1..43"
        except Exception as error:  # a night the predictor cannot answer is reported, not scored
            return t, None, time.time() - begun, f"{type(error).__name__}: {error}"
        finally:
            os.remove(path)
        return t, pick, time.time() - begun, None

    with ThreadPoolExecutor(jobs) as pool:
        results = sorted(pool.map(one, range(start, nights)))

    failures = [(t, error) for t, pick, _, error in results if pick is None]
    seconds = [s for _, _, s, _ in results]
    tally = {g: {"draws": 0, "top2": 0, "brank": 0.0, "top5": 0, "mrank": 0.0} for g in ("baloto", "revancha")}
    for t, pick, _, _ in results:
        if pick is None:
            continue
        for g in ("baloto", "revancha"):
            drawn = data[g][t]
            balls, mains = pick[g]["balls"], pick[g]["mains"]
            row = tally[g]
            row["draws"] += 1
            row["top2"] += int(drawn["super"] in balls[:2])
            row["brank"] += balls.index(drawn["super"]) + 1
            row["top5"] += len(set(mains[:PICK]) & set(drawn["main"]))
            row["mrank"] += sum(mains.index(n) + 1 for n in drawn["main"]) / PICK

    def summary(rows):
        n = sum(r["draws"] for r in rows)
        if n == 0:
            return {"draws": 0}
        top2 = sum(r["top2"] for r in rows)
        brank = sum(r["brank"] for r in rows) / n
        top5 = sum(r["top5"] for r in rows)
        mrank = sum(r["mrank"] for r in rows) / n
        return {
            "draws": n,
            "top2": top2, "top2_expected": n * 2 / BALLS, "top2_z": (top2 - n * 2 / BALLS) / math.sqrt(n * VAR_TOP2),
            "brank": brank, "brank_z": (8.5 - brank) / math.sqrt(VAR_BRANK / n),
            "top5": top5, "top5_per_draw": top5 / n, "top5_z": (top5 - n * MEAN_TOP5) / math.sqrt(n * VAR_TOP5),
            "mrank": mrank, "mrank_z": (22 - mrank) / math.sqrt(VAR_MRANK / n),
        }

    report = {
        "name": name, "nights": nights - start, "first": data["baloto"][start]["date"], "last": data["baloto"][-1]["date"],
        "baloto": summary([tally["baloto"]]), "revancha": summary([tally["revancha"]]),
        "pooled": summary([tally["baloto"], tally["revancha"]]),
        "seconds_per_call": {"mean": sum(seconds) / len(seconds), "max": max(seconds)},
        "failures": failures[:5], "failed_nights": len(failures),
    }
    json.dump(report, open(out_path, "w"), indent=1)
    p = report["pooled"]
    if p["draws"]:
        print(f"{name}: {p['draws']} draws | top2 {p['top2']} vs {p['top2_expected']:.1f} (z {p['top2_z']:+.2f}) | "
              f"ball rank {p['brank']:.3f} (z {p['brank_z']:+.2f}) | top5 {p['top5_per_draw']:.4f} a draw (z {p['top5_z']:+.2f}) | "
              f"main rank {p['mrank']:.3f} (z {p['mrank_z']:+.2f}) | {report['seconds_per_call']['max']:.1f} s max, "
              f"{len(failures)} failed")
    else:
        print(f"{name}: no night scored; first failure: {failures[:1]}")


main()
