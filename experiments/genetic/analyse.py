"""
Scores the walk-forward run of `wf.py`, and the repository's second script,
`test_showns.py`, replayed on the same draws.

test_showns.py, as written: the numbers that did not come out in the ten draws
before the latest one (it reads rows[1:11], skipping the newest draw), joined
with seven random numbers, and six drawn from that pool. Adapted to Baloto:
five mains from the 43, with six random numbers joined (the pick plus one, as
seven is for six), and the Súper Balota by the same rule on its own pool of 16
(two random balls joined to those absent). Seeded per draw.

  python -I analyse.py <draws.json> <wf-output.json> [summary.json]
"""

import json
import math
import random
import sys
from math import comb

MAIN_POOL, MAIN_PICK, SUPER_POOL = 43, 5, 16
START = 400

draws = json.load(open(sys.argv[1]))
runs = json.load(open(sys.argv[2]))

# Exact chance figures for one ticket in one draw.
p_main = [comb(MAIN_PICK, m) * comb(MAIN_POOL - MAIN_PICK, MAIN_PICK - m) / comb(MAIN_POOL, MAIN_PICK) for m in range(6)]
mean_main = sum(m * p for m, p in enumerate(p_main))
var_main = sum(m * m * p for m, p in enumerate(p_main)) - mean_main ** 2


def pts(r):
    return 100 if r > 5 else 75 if r > 4 else 50 if r > 3 else 25 if r > 2 else 0


dist_points = {}
for m, p in enumerate(p_main):
    for s, q in ((0, 15 / 16), (1, 1 / 16)):
        dist_points[pts(m + s)] = dist_points.get(pts(m + s), 0) + p * q
mean_points = sum(v * p for v, p in dist_points.items())
p_three = sum(p for v, p in dist_points.items() if v > 0)        # three or more matches, Súper counted
var_points = sum(v * v * p for v, p in dist_points.items()) - mean_points ** 2


def binom_two_sided(k, n, p):
    pmf = [comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]
    return min(1.0, 2 * min(sum(pmf[k:]), sum(pmf[:k + 1])))


def z(observed, expected, variance):
    return (observed - expected) / math.sqrt(variance)


def score_tickets(tickets, game):
    """One ticket a draw: Súper hits, main matches, the repository's points."""
    hits = matches = points = three = n = 0
    for t, ticket in tickets:
        if ticket is None:
            continue
        drawn = draws[game][t]
        m = len(set(ticket["main"]) & set(drawn["main"]))
        s = int(ticket["super"] == drawn["super"])
        hits += s
        matches += m
        points += pts(m + s)
        three += int(m + s >= 3)
        n += 1
    return {
        "draws": n,
        "super_hits": hits, "super_expected": n / SUPER_POOL,
        "super_z": z(hits, n / SUPER_POOL, n * (1 / SUPER_POOL) * (15 / SUPER_POOL)),
        "super_p": binom_two_sided(hits, n, 1 / SUPER_POOL),
        "main_per_draw": matches / n, "main_z": z(matches, n * mean_main, n * var_main),
        "points_per_draw": points / n, "points_z": z(points, n * mean_points, n * var_points),
        "three_plus": three, "three_plus_expected": n * p_three, "three_plus_p": binom_two_sided(three, n, p_three),
    }


def showns_ticket(game, t):
    rows = draws[game][:t][::-1]                      # rows[0] is the newest draw, as in the Excel file
    window = rows[1:11]
    rng = random.Random(t * 2 + (game == "revancha"))
    absent = sorted(set(range(1, MAIN_POOL + 1)) - {n for row in window for n in row["main"]})
    pool = set(rng.sample(range(1, MAIN_POOL + 1), MAIN_PICK + 1)) | set(absent)
    main = sorted(rng.sample(sorted(pool), MAIN_PICK))
    absent_super = sorted(set(range(1, SUPER_POOL + 1)) - {row["super"] for row in window})
    pool_super = set(rng.sample(range(1, SUPER_POOL + 1), 2)) | set(absent_super)
    return {"main": main, "super": rng.sample(sorted(pool_super), 1)[0]}


summary = {"chance": {"main_per_draw": mean_main, "points_per_draw": mean_points, "super": 1 / SUPER_POOL}}
for game in ("baloto", "revancha"):
    rows = [r for r in runs if r["game"] == game]
    if not rows:
        continue
    best = score_tickets([(r["t"], r["tickets"][0]) for r in rows], game)

    # In sample: the same best vector on the 100 draws it was fitted to.
    n_fit = 100 * len(rows)
    fit_main = sum(r["train_main_matches"] for r in rows)
    fit_super = sum(r["train_super_hits"] for r in rows)
    fit_points = sum(r["train_points"] for r in rows)
    in_sample = {
        "main_per_draw": fit_main / n_fit, "super_rate": fit_super / n_fit, "points_per_draw": fit_points / n_fit,
    }

    # The ten tickets the repository prints: any Súper hit, against the distinct balls they carry.
    night_hits = 0
    night_expected = 0.0
    played = 0
    for r in rows:
        tickets = [x for x in r["tickets"] if x is not None]
        balls = {x["super"] for x in tickets}
        drawn = draws[game][r["t"]]
        night_hits += int(drawn["super"] in balls)
        night_expected += len(balls) / SUPER_POOL
        played += len(tickets)
    distinct_mean = night_expected * SUPER_POOL / len(rows)

    showns = score_tickets([(t, showns_ticket(game, t)) for t in range(START, len(draws[game]))], game)
    summary[game] = {
        "best": best, "in_sample": in_sample,
        "ten": {"nights": len(rows), "tickets": played, "distinct_balls_mean": distinct_mean,
                "super_nights": night_hits, "super_expected": night_expected},
        "showns": showns,
        "unbuildable_tickets": sum(x is None for r in rows for x in r["tickets"]),
        "first": rows[0]["date"], "last": rows[-1]["date"],
    }

    print(f"\n{game.upper()} — {len(rows)} draws, {rows[0]['date']} to {rows[-1]['date']}")
    print(f"  chance, one ticket a draw: {mean_main:.4f} main matches, Súper 1/16, {mean_points:.3f} points")
    print(f"  GA best ticket, fitted on the 100 draws before (in sample): {in_sample['main_per_draw']:.4f} main matches, "
          f"Súper {in_sample['super_rate']:.2%}, {in_sample['points_per_draw']:.3f} points")
    print(f"  GA best ticket on the next draw (out of sample): {best['main_per_draw']:.4f} main matches (z {best['main_z']:+.2f}), "
          f"Súper {best['super_hits']}/{best['draws']} against {best['super_expected']:.1f} (z {best['super_z']:+.2f}, p {best['super_p']:.2f}), "
          f"{best['points_per_draw']:.3f} points (z {best['points_z']:+.2f}); three or more matches {best['three_plus']} times "
          f"against {best['three_plus_expected']:.1f} (p {best['three_plus_p']:.2f})")
    print(f"  GA's ten printed tickets: {distinct_mean:.2f} distinct Súper Balotas a night on average; "
          f"some ticket hit on {night_hits} nights against {night_expected:.1f}")
    print(f"  test_showns rule: {showns['main_per_draw']:.4f} main matches (z {showns['main_z']:+.2f}), "
          f"Súper {showns['super_hits']}/{showns['draws']} against {showns['super_expected']:.1f} (z {showns['super_z']:+.2f})")
    print(f"  tickets the generator could not build: {summary[game]['unbuildable_tickets']}")

if len(sys.argv) > 3:
    json.dump(summary, open(sys.argv[3], "w"), indent=2)
