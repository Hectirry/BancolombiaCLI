#!/usr/bin/env python3
"""
Score a blind pattern hunter on the draws it never saw.

  python3 -I score_claims.py <sorteos.csv> <first hidden date> <hunter.py> [--sims 3000] [--out file.json]

The hunter's file defines CLAIMS (name, what, direction, stat, p_real) and
pick(draws). Each claim's statistic is computed on the hidden draws and on
fair machines drawing on the same dates; its p is the share of fair machines
at least as far in the direction the hunter claimed. The picker is replayed
night by night over the hidden nights, each time given every draw before the
night, two tickets on both draws.
"""
import argparse
import csv
import importlib.util
import json
import math
import random
import sys
from multiprocessing import Pool

N, K, B = 43, 5, 16
MATCH_MEAN = K * K / N
MATCH_VAR = K * (K / N) * ((N - K) / N) * ((N - K) / (N - 1))
P_THREE = 7221 / 962598


def load(path):
    rows = list(csv.DictReader(open(path, newline="")))
    draws = [{"fecha": r["fecha"], "juego": r["juego"], "nums": sorted(int(r["n%d" % i]) for i in range(1, 6)),
              "sb": int(r["superbalota"])} for r in rows]
    draws.sort(key=lambda d: (d["fecha"], d["juego"]))  # baloto before revancha
    return draws


def fair(hidden, rng):
    return [{"fecha": d["fecha"], "juego": d["juego"], "nums": sorted(rng.sample(range(1, N + 1), K)),
             "sb": rng.randint(1, B)} for d in hidden]


_G = {}


def _null(seed):
    rng = random.Random(seed)
    sim = fair(_G["hidden"], rng)
    return [float(c["stat"](sim)) for c in _G["claims"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("cut")
    ap.add_argument("hunter")
    ap.add_argument("--sims", type=int, default=3000)
    ap.add_argument("--out")
    a = ap.parse_args()

    draws = load(a.csv)
    hidden = [d for d in draws if d["fecha"] >= a.cut]
    spec = importlib.util.spec_from_file_location("hunter", a.hunter)
    hunter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hunter)
    claims = list(hunter.CLAIMS)[:5]
    print(f"{a.hunter}: {len(claims)} claims; {len(hidden)} hidden draws from {hidden[0]['fecha']} to {hidden[-1]['fecha']}; "
          f"{a.sims} fair machines")

    _G["hidden"], _G["claims"] = hidden, claims
    real = [float(c["stat"](hidden)) for c in claims]
    with Pool(4) as pool:  # fork: the workers see the imported hunter
        null = pool.map(_null, range(1, a.sims + 1), chunksize=50)
    out_claims = []
    for i, c in enumerate(claims):
        d = [r[i] for r in null]
        mean = sum(d) / len(d)
        sd = math.sqrt(sum((x - mean) ** 2 for x in d) / len(d))
        if c["direction"] == "+":
            p = (sum(x >= real[i] for x in d) + 1) / (len(d) + 1)
        else:
            p = (sum(x <= real[i] for x in d) + 1) / (len(d) + 1)
        z = (real[i] - mean) / sd if sd > 0 else 0.0
        kept = (z > 0) == (c["direction"] == "+")
        out_claims.append({"name": c["name"], "what": c["what"], "direction": c["direction"],
                           "hunterProbabilityReal": c.get("p_real"), "hidden": real[i], "fair": mean, "sd": sd,
                           "z": z, "p": p, "sameSideAsClaimed": kept})
        print(f"  {c['name']:28s} claimed {c['direction']}  hidden {real[i]:.4f}  fair {mean:.4f} ± {sd:.4f}  "
              f"z {z:+.2f}  p {p:.4f}  ({'same side' if kept else 'OTHER side'}; hunter's own odds {c.get('p_real')})")
        print(f"      {c['what']}")

    # the picker, night by night
    nights = sorted({d["fecha"] for d in hidden if d["juego"] == "baloto"} & {d["fecha"] for d in hidden if d["juego"] == "revancha"})
    by_date = {}
    for d in draws:
        by_date.setdefault(d["fecha"], []).append(d)
    ball_nights = 0
    ball_expected = 0.0
    ball_var = 0.0
    matches = [0, 0]
    three = 0
    best = 0
    same_ball = 0
    shared = 0
    changed = 0
    last = None
    for night in nights:
        history = [d for d in draws if d["fecha"] < night]
        tickets = hunter.pick(history)
        assert len(tickets) == 2, "two tickets"
        for nums, ball in tickets:
            assert len(set(nums)) == 5 and all(1 <= x <= N for x in nums) and 1 <= ball <= B, (nums, ball)
        text = str(tickets)
        if last is not None and text != last:
            changed += 1
        last = text
        balls = {t[1] for t in tickets}
        p = 1 - (1 - len(balls) / B) ** 2
        ball_expected += p
        ball_var += p * (1 - p)
        same_ball += len(balls) == 1
        shared += len(set(tickets[0][0]) & set(tickets[1][0]))
        hit = False
        for d in by_date[night]:
            if d["sb"] in balls:
                hit = True
            for i, (nums, _) in enumerate(tickets):
                m = len(set(nums) & set(d["nums"]))
                matches[i] += m
                three += m >= 3
                best = max(best, m)
        ball_nights += hit
    n = 2 * len(nights)
    zb = (ball_nights - ball_expected) / math.sqrt(ball_var)
    zt = [(matches[i] - n * MATCH_MEAN) / math.sqrt(n * MATCH_VAR) for i in range(2)]
    print(f"  picker, {len(nights)} hidden nights: nights with the ball {ball_nights} against {ball_expected:.1f} (z {zb:+.2f}); "
          f"ticket 1 {matches[0] / n:.4f} a draw (z {zt[0]:+.2f}), ticket 2 {matches[1] / n:.4f} (z {zt[1]:+.2f}) against {MATCH_MEAN:.4f}; "
          f"three or more {three} against {2 * n * P_THREE:.1f} (best {best}); same ball on {same_ball} nights, "
          f"{shared / len(nights):.2f} numbers shared; pair changed on {changed} of {len(nights) - 1} nights")
    if a.out:
        json.dump({"hunter": a.hunter, "hiddenDraws": len(hidden), "from": hidden[0]["fecha"], "to": hidden[-1]["fecha"],
                   "sims": a.sims, "claims": out_claims,
                   "picker": {"nights": len(nights), "ballNights": ball_nights, "ballExpected": ball_expected, "ballZ": zb,
                              "ticketMatchesPerDraw": [matches[0] / n, matches[1] / n], "ticketZ": zt,
                              "threeOrMore": three, "threeOrMoreExpected": 2 * n * P_THREE, "bestMatch": best,
                              "sameBallNights": same_ball, "sharedNumbersPerNight": shared / len(nights),
                              "nightsPairChanged": changed}}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    sys.exit(main())
