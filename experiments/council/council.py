"""
A council: the five frozen predictors of the blind challenge vote on one night.

On 2026-12-30 the owner asked for the night's numbers "using all your potential
to do this in a different way". The five models of `experiments/challenge/`
(mechanism and schedule, time and frequency, information theory, automated rule
search, pretrained models) had each been scored alone and had never been asked
together. This asks them together. The rule was written, and committed, before
its replay was run; nothing in it is tuned:

  vote     every model ranks the 16 balls and the 43 numbers for Baloto and for
           Revancha. A place in a ranking is worth (size - place) points, and
           the ten rankings (five models, two draws) weigh the same: a ticket
           plays both draws with the same numbers.
  balls    the best-voted balls that no ticket on record for the night carries,
           one per ticket (rule 2 of CLAUDE.md); ties to the lower ball.
  numbers  the five numbers with the most points whose amplitude is typical,
           24-35 (experiments/amplitude); the next ticket takes the best five
           among those left, so no number is shared (rule 5). Numbers of the
           tickets on record for the night are left out too.

  python3 -I council.py replay <history.json> <models dir> <out.json> [start = 859] [jobs = 4]
  python3 -I council.py ticket <history.json> <models dir> [tickets = 2] [--balls "n n"] [--avoid "n n n"]

<history.json> comes from `bun experiments/genetic/export.ts <file> --since
2018-01-03`, the history the models were built on. <models dir> holds the five
submissions as they were run (M, T, I, E, N) and their interpreters: `venv` for
the first four and `N/venv` for the pretrained models.
"""

import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

BALLS, MAINS, PICK = 16, 43, 5
LOW, HIGH = 24, 35
VOTERS = "MTIEN"
GAMES = ("baloto", "revancha")


def ask(models, voter, history):
    python = os.path.join(models, "N", "venv", "bin", "python") if voter == "N" else os.path.join(models, "venv", "bin", "python")
    folder = os.path.join(models, voter)
    run = subprocess.run([python, os.path.join(folder, "predict.py"), history], capture_output=True, text=True,
                         timeout=180, cwd=folder)
    lines = [line for line in run.stdout.splitlines() if line.strip().startswith("{")]
    if not lines:
        raise RuntimeError(f"{voter} printed nothing: {run.stderr.strip()[-300:]}")
    pick = json.loads(lines[-1])
    for g in GAMES:
        assert sorted(pick[g]["balls"]) == list(range(1, BALLS + 1))
        assert sorted(pick[g]["mains"]) == list(range(1, MAINS + 1))
    return pick


def votes(models, data, t, work):
    """Every model's rankings for night t, built from the nights before it."""
    path = os.path.join(work, f"history-{t}.json")
    json.dump({g: data[g][:t] for g in GAMES}, open(path, "w"))
    try:
        return {v: ask(models, v, path) for v in VOTERS}
    finally:
        os.remove(path)


def points(picks):
    balls, mains = [0] * (BALLS + 1), [0] * (MAINS + 1)
    for pick in picks.values():
        for g in GAMES:
            for place, b in enumerate(pick[g]["balls"], 1):
                balls[b] += BALLS - place
            for place, n in enumerate(pick[g]["mains"], 1):
                mains[n] += MAINS - place
    return balls, mains


def quintet(mains, taken):
    """Most points with amplitude 24-35; for each (lowest, highest) the best three between are its best."""
    free = [n for n in range(1, MAINS + 1) if n not in taken]
    best = None
    for lo in free:
        for hi in free:
            if not LOW <= hi - lo <= HIGH:
                continue
            inside = sorted((n for n in free if lo < n < hi), key=lambda n: (-mains[n], n))[: PICK - 2]
            if len(inside) < PICK - 2:
                continue
            ticket = sorted([lo, hi, *inside])
            key = (-sum(mains[n] for n in ticket), ticket)
            if best is None or key < best:
                best = key
    return best[1]


def tickets(picks, count, no_balls=(), no_numbers=()):
    balls, mains = points(picks)
    order = [b for b in sorted(range(1, BALLS + 1), key=lambda b: (-balls[b], b)) if b not in no_balls]
    taken, out = set(no_numbers), []
    for k in range(count):
        main = quintet(mains, taken)
        taken |= set(main)
        out.append({"main": main, "super": order[k]})
    return out


def replay(data, models, out_path, start, jobs):
    nights = len(data["baloto"])
    with tempfile.TemporaryDirectory() as work, ThreadPoolExecutor(jobs) as pool:
        rows = list(pool.map(lambda t: (t, votes(models, data, t, work)), range(start, nights)))
    json.dump([{"night": data["baloto"][t]["date"], "votes": v} for t, v in rows], open(out_path, "w"))
    hits, matches, per_game = 0, [0, 0], {g: 0 for g in GAMES}
    for t, v in rows:
        pair = tickets(v, 2)
        night = False
        for g in GAMES:
            drawn = data[g][t]
            hit = drawn["super"] in [x["super"] for x in pair]
            per_game[g] += hit
            night |= hit
            for k, x in enumerate(pair):
                matches[k] += len(set(x["main"]) & set(drawn["main"]))
        hits += night
    n = len(rows)
    p = 1 - (1 - 2 / BALLS) ** 2
    print(f"{n} nights, {data['baloto'][start]['date']} to {data['baloto'][-1]['date']}, two tickets with Revancha")
    print(f"nights with the ball: {hits} against {n * p:.1f} (z {(hits - n * p) / math.sqrt(n * p * (1 - p)):+.2f}); "
          + ", ".join(f"{g} {c} of {n} against {n * 2 / BALLS:.1f}" for g, c in per_game.items()))
    mean = PICK * PICK / MAINS
    var = PICK * (PICK / MAINS) * (1 - PICK / MAINS) * (MAINS - PICK) / (MAINS - 1)
    for k in (0, 1):
        print(f"ticket {k + 1}: {matches[k] / (2 * n):.4f} matches a draw against {mean:.4f} "
              f"(z {(matches[k] - 2 * n * mean) / math.sqrt(2 * n * var):+.2f})")


def main():
    args = sys.argv[1:]
    flags = {}
    for flag in ("--balls", "--avoid"):
        if flag in args:
            i = args.index(flag)
            flags[flag] = [int(x) for x in args[i + 1].split()]
            del args[i : i + 2]
    command, history, models = args[0], args[1], os.path.abspath(args[2])
    data = json.load(open(history))
    if command == "replay":
        replay(data, models, args[3], int(args[4]) if len(args) > 4 else 859, int(args[5]) if len(args) > 5 else 4)
        return
    with tempfile.TemporaryDirectory() as work:
        picks = votes(models, data, len(data["baloto"]), work)
    balls, _ = points(picks)
    print(f"votes built from the {len(data['baloto'])} nights up to {data['baloto'][-1]['date']}")
    for v, pick in picks.items():
        print(f"  {v}: first balls {pick['baloto']['balls'][:3]} in Baloto, {pick['revancha']['balls'][:3]} in Revancha")
    print("  balls by points:", " ".join(f"{b}({balls[b]})" for b in sorted(range(1, BALLS + 1), key=lambda b: (-balls[b], b))))
    for x in tickets(picks, int(args[3]) if len(args) > 3 else 2, flags.get("--balls", ()), flags.get("--avoid", ())):
        print(" ".join(f"{n:02d}" for n in x["main"]), "+", f"{x['super']:02d}")


main()
