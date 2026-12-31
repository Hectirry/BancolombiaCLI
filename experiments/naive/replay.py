"""
Replays, on past nights, the method a fresh agent handed in for winning Baloto.

On 2026-12-30 the owner asked for "an agent that has not learned" to try to
win. The agent saw the history of draws and nothing of this repository, and
handed back a script that prints two tickets from the draws before a night.
This runs that script once per past night, giving it only the earlier draws,
and counts what the two tickets, played with Revancha, would have done.

  python3 -I replay.py <interpreter> <script.py> <sorteos.csv> [first night = 401] [jobs = 4]

<sorteos.csv>: fecha, juego (baloto | revancha), n1..n5, superbalota. A night
is a date with both draws; the script also sees the Baloto-only nights of 2017.
"""

import csv
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

BALLS, MAINS, PICK = 16, 43, 5
MEAN = PICK * PICK / MAINS
VAR = PICK * (PICK / MAINS) * (1 - PICK / MAINS) * (MAINS - PICK) / (MAINS - 1)


def parse(line):
    left, right = line.split("+")
    main, ball = sorted(int(x) for x in left.split()), int(right)
    assert len(set(main)) == PICK and 1 <= main[0] and main[-1] <= MAINS and 1 <= ball <= BALLS, line
    return main, ball


def main():
    interpreter, script, path = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3]
    first = int(sys.argv[4]) if len(sys.argv) > 4 else 401
    jobs = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    rows = list(csv.reader(open(path)))
    header, rows = rows[0], sorted(rows[1:])
    by_date = {}
    for r in rows:
        by_date.setdefault(r[0], {})[r[1]] = ([int(x) for x in r[2:7]], int(r[7]))
    nights = [d for d in sorted(by_date) if len(by_date[d]) == 2]
    work = tempfile.mkdtemp(prefix="naive-")

    def one(date):
        history = os.path.join(work, f"{date}.csv")
        with open(history, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(r for r in rows if r[0] < date)
        try:
            run = subprocess.run([interpreter, script, history], capture_output=True, text=True, timeout=60)
            lines = [x for x in run.stdout.splitlines() if "+" in x]
            assert len(lines) == 2, run.stderr.strip()[-300:] or run.stdout[-300:]
            return date, [parse(x) for x in lines], None
        except Exception as error:
            return date, None, f"{type(error).__name__}: {error}"
        finally:
            os.remove(history)

    with ThreadPoolExecutor(jobs) as pool:
        out = list(pool.map(one, nights[first - 1:]))
    failed = [(d, e) for d, t, e in out if t is None]
    out = [(d, t) for d, t, _ in out if t is not None]
    n = len(out)
    hits = expected = variance = same_ball = shared = prizes = changed = best = 0
    matches = [0, 0]
    previous = None
    for date, pair in out:
        balls = {b for _, b in pair}
        p = 1 - (1 - len(balls) / BALLS) ** 2
        expected += p
        variance += p * (1 - p)
        same_ball += len(balls) == 1
        shared += len(set(pair[0][0]) & set(pair[1][0]))
        changed += previous is not None and pair != previous
        previous = pair
        hit = prize = False
        for g in ("baloto", "revancha"):
            drawn, ball = by_date[date][g]
            hit |= ball in balls
            for k, (main, b) in enumerate(pair):
                m = len(set(main) & set(drawn))
                matches[k] += m
                best = max(best, m)
                prize |= m >= 3 or b == ball
        hits += hit
        prizes += prize
    print(f"{n} nights, {out[0][0]} to {out[-1][0]}, two tickets with Revancha; {len(failed)} failed {failed[:2]}")
    print(f"nights with the Súper Balota: {hits} against {expected:.1f} for the balls it played "
          f"(z {(hits - expected) / math.sqrt(variance):+.2f}); a pair with distinct balls expects {n * (1 - (1 - 2 / BALLS) ** 2):.1f}")
    print(f"nights with the same ball on both tickets: {same_ball}; numbers shared by the two tickets, mean {shared / n:.2f}")
    for k in (0, 1):
        print(f"ticket {k + 1}: {matches[k] / (2 * n):.4f} matches a draw against {MEAN:.4f} "
              f"(z {(matches[k] - 2 * n * MEAN) / math.sqrt(2 * n * VAR):+.2f})")
    print(f"nights with any prize: {prizes} ({100 * prizes / n:.2f} %; a disjoint pair with distinct balls: 25.72 %); "
          f"most numbers matched by one ticket in one draw: {best}; the pair changed on {changed} of {n - 1} nights")


main()
