"""
gnh1201/lotto_genetic_algorithm, adapted to Baloto and Revancha, walk-forward.

The repository (commit e64d9b2, 2025-07-28) fits four integers (a, b, c, e)
with a genetic algorithm so that a Mersenne Twister seeded with
int(x*a + n*b + c*d + e) -- x the draw number, n the position, d the number
generated just before -- reproduces the last 100 draws of the Korean Lotto
6/45, and then plays what that generator gives for the next draw number.
`test_showns.py`, its second script, plays numbers absent from recent draws
mixed with random ones.

What is kept unchanged: the generator (`make_num`, read from the clone and
checked here against the fast version used for the runs), the chained
draw-by-draw construction with its duplicate redraws, the scoring (3, 4, 5
and 6 matches score 25, 50, 75 and 100), the training window (the last 100
draws), the genetic algorithm (`geneticalgorithm2` 6.2.12, the API the
repository calls, with its own parameters: four integers in 0..10 000, 255
iterations, defaults otherwise), and the tickets it hands out: the best
individual, then nine distinct individuals of the last generation.

What had to change, because Baloto is not Lotto 6/45:
  * five main numbers from 1..43 and a Súper Balota from its own pool 1..16,
    generated sixth, chained on the fifth main number, never deduplicated
    against the mains (it is another machine);
  * a match is a main number in common, plus one for the Súper Balota;
  * `make_num(…, 1, 45)` gives 1..44 in the original (45 can never come out);
    here the upper bound is the pool plus one, so every number can;
  * x is the position of the draw in the history since 2018 (the original
    uses the official draw number: any integer that grows by one per draw
    plays the same part in the seed);
  * the duplicate counter starts at 8, the value of the original's
    prediction loop, in both fitting and prediction (the original uses 9
    while fitting seven numbers with the bonus, 8 when predicting six);
  * the redraw of a repeated number stops after 1 000 attempts. In the
    original it can loop for ever: with b = 0 the seed no longer moves with
    the counter and the same number comes back (one parameter in 10 001, and
    the algorithm evaluates about 25 000 vectors a run). `geneticalgorithm2`
    calls the function without its timeout, so the original hangs. Here such a
    vector scores 0, the worst, and a ticket it cannot build is not played.

Every draw from the 401st on is predicted from the 100 draws before it only,
on each machine separately. The run is seeded (the original is not), so it
reproduces.

  python -I wf.py <clone> <draws.json> <out.json> [jobs=4] [start=400]
  python -I wf.py <clone> check
"""

import ast
import json
import math
import random
import sys
import time
from multiprocessing import Pool

import numpy as np
from geneticalgorithm2 import geneticalgorithm2 as ga

MAIN_POOL, MAIN_PICK, SUPER_POOL = 43, 5, 16
WINDOW = 100                        # rows = df.values[:100]
K_START = 8                         # _k = 8 in the prediction loop
VARBOUND = np.array([[0, 10000]] * 4)
PARAMS = {'max_num_iteration': 255}
TABLE_SIZE = 13_500_000             # seeds below this come from a table
TABLE_PATH = None                   # set in main; workers load it read-only
MAX_REDRAWS = 1000                  # the original has no limit and can hang

# ---------------------------------------------------------------------------
# The generator. np.random.RandomState(...).seed(s) with an integer below 2**32
# is MT19937's init_genrand(s), and .random() is (a >> 5, b >> 6) of its first
# two outputs. Those depend on the initial words 0, 1, 2, 397 and 398 only.
# ---------------------------------------------------------------------------

def first_double(seeds):
    s = np.asarray(seeds, dtype=np.uint64).astype(np.uint32)
    k0 = s.copy()
    cur = s.copy()
    k1 = k2 = k397 = k398 = None
    mult = np.uint32(1812433253)
    for pos in range(1, 399):
        cur = mult * (cur ^ (cur >> np.uint32(30))) + np.uint32(pos)
        if pos == 1:
            k1 = cur
        elif pos == 2:
            k2 = cur
        elif pos == 397:
            k397 = cur
        elif pos == 398:
            k398 = cur
    upper, lower, matrix_a = np.uint32(0x80000000), np.uint32(0x7fffffff), np.uint32(0x9908b0df)

    def twist(ki, kj, km):
        y = (ki & upper) | (kj & lower)
        return km ^ (y >> np.uint32(1)) ^ ((y & np.uint32(1)) * matrix_a)

    def temper(y):
        y = y ^ (y >> np.uint32(11))
        y = y ^ ((y << np.uint32(7)) & np.uint32(0x9d2c5680))
        y = y ^ ((y << np.uint32(15)) & np.uint32(0xefc60000))
        return y ^ (y >> np.uint32(18))

    a = temper(twist(k0, k1, k397)) >> np.uint32(5)
    b = temper(twist(k1, k2, k398)) >> np.uint32(6)
    return (a.astype(np.float64) * 67108864.0 + b.astype(np.float64)) / 9007199254740992.0


def build_table(size, chunk=1_500_000):
    table = np.empty(size, dtype=np.float64)
    for start in range(0, size, chunk):
        stop = min(size, start + chunk)
        table[start:stop] = first_double(np.arange(start, stop, dtype=np.uint64))
    return table


_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        _TABLE = np.load(TABLE_PATH, mmap_mode='r') if TABLE_PATH else build_table(TABLE_SIZE)
    return _TABLE


def make(x, n, a, b, c, d, e, lo, hi):
    """Vectorised make_num: lo + floor((hi - lo) * random()) for seed int(x*a + n*b + c*d + e)."""
    seed = np.floor(np.asarray(x, dtype=np.float64) * a + np.asarray(n, dtype=np.float64) * b
                    + c * np.asarray(d, dtype=np.float64) + e).astype(np.int64)
    t = table()
    u = np.empty(seed.shape, dtype=np.float64)
    inside = seed < len(t)
    u[inside] = t[seed[inside]]
    if not inside.all():
        u[~inside] = first_double(seed[~inside])
    return lo + np.floor((hi - lo) * u).astype(np.int64)


def chain(xs, X, picks, hi, k_start):
    """
    The original's construction of `picks` distinct numbers per draw, vectorised
    over draws. Returns the numbers and, per draw, whether they could be built
    within MAX_REDRAWS redraws.
    """
    a, b, c, e = (float(v) for v in X)
    n = len(xs)
    out = np.zeros((n, picks), dtype=np.int64)
    k = np.full(n, k_start, dtype=np.int64)
    prev = np.zeros(n, dtype=np.int64)
    ok = np.ones(n, dtype=bool)
    for pos in range(1, picks + 1):
        num = make(xs, pos, a, b, c, prev, e, 1, hi)
        dup = (out[:, :pos - 1] == num[:, None]).any(axis=1)
        redraws = 0
        while dup.any():
            if redraws == MAX_REDRAWS:
                ok &= ~dup
                break
            i = np.nonzero(dup)[0]
            num[i] = make(xs[i], k[i], a, b, c, num[i], e, 1, hi)
            k[i] += 1
            redraws += 1
            dup = np.zeros(n, dtype=bool)
            dup[i] = (out[i, :pos - 1] == num[i, None]).any(axis=1)
        out[:, pos - 1] = num
        prev = num
    return out, ok


def baloto_tickets(xs, X):
    mains, ok = chain(xs, X, MAIN_PICK, MAIN_POOL + 1, K_START)
    a, b, c, e = (float(v) for v in X)
    sup = make(xs, MAIN_PICK + 1, a, b, c, mains[:, -1], e, 1, SUPER_POOL + 1)
    return mains, sup, ok


def points(result):
    return np.select([result > 5, result > 4, result > 3, result > 2], [100, 75, 50, 25], 0)


def main_matches(mains, drawn):
    return (mains[:, :, None] == drawn[:, None, :]).any(axis=2).sum(axis=1)


def baloto_fitness(xs, drawn_main, drawn_super, X):
    mains, sup, ok = baloto_tickets(xs, X)
    if not ok.all():
        return 0
    result = main_matches(mains, drawn_main) + (sup == drawn_super)
    return -int(points(result).sum())

# ---------------------------------------------------------------------------
# Checks against the clone's own code
# ---------------------------------------------------------------------------

def theirs(clone):
    """make_num and f from the clone's main.py, unchanged, without running the script."""
    source = open(f"{clone}/main.py", encoding="utf-8").read()
    tree = ast.parse(source)
    defs = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ("make_num", "f")]
    namespace = {"math": math, "np": np}
    exec(compile(ast.Module(body=defs, type_ignores=[]), "main.py", "exec"), namespace)
    return namespace


def check(clone):
    ns = theirs(clone)
    make_num = ns["make_num"]
    rng = random.Random(1)
    # 1. The generator, value for value.
    bad = 0
    for _ in range(3000):
        x, n = rng.randint(1, 1300), rng.randint(1, 40)
        a, b, c, d, e = (rng.randint(0, 10000) for _ in range(5))
        d = rng.randint(0, 45)
        mine = int(make(np.array([x]), np.array([n]), a, b, c, np.array([d]), e, 1, 45)[0])
        bad += mine != make_num(x, n, a, b, c, d, e, 1, 45)
    print(f"make_num: {3000 - bad} of 3000 values identical to the clone's")
    # 2. Their f, unchanged, on synthetic Lotto 6/45 rows, against the vectorised chain.
    rows = []
    for i in range(100):
        rows.append([1000 + i] + rng.sample(range(1, 46), 7))
    ns["rows"] = np.array(rows)
    xs = np.array([r[0] for r in rows])
    drawn = np.array([r[1:] for r in rows])
    bad = 0
    for _ in range(40):
        X = [float(rng.randint(0, 10000)) for _ in range(4)]
        gen, _ = chain(xs, X, 7, 45, 9)
        mine = -int(points(main_matches(gen, drawn)).sum())
        bad += mine != ns["f"](X)
    print(f"their f (Lotto 6/45, unchanged): {40 - bad} of 40 parameter vectors scored identically")
    # 3. The Baloto adaptation, vectorised, against a line-by-line transcription of f.
    draws = [(1000 + i, sorted(rng.sample(range(1, 44), 5)), rng.randint(1, 16)) for i in range(100)]
    xs = np.array([d[0] for d in draws])
    dm = np.array([d[1] for d in draws])
    ds = np.array([d[2] for d in draws])
    bad = 0
    for _ in range(40):
        X = [float(rng.randint(0, 10000)) for _ in range(4)]
        score = 0
        for x, N, S in draws:
            _N, _num, k = [], 0, K_START
            for n in range(1, MAIN_PICK + 1):
                _num = make_num(x, n, X[0], X[1], X[2], _num, X[3], 1, MAIN_POOL + 1)
                while _num in _N:
                    _num = make_num(x, k, X[0], X[1], X[2], _num, X[3], 1, MAIN_POOL + 1)
                    k += 1
                _N.append(_num)
            _S = make_num(x, MAIN_PICK + 1, X[0], X[1], X[2], _num, X[3], 1, SUPER_POOL + 1)
            result = len(set(N) & set(_N)) + (1 if _S == S else 0)
            score += 100 if result > 5 else 75 if result > 4 else 50 if result > 3 else 25 if result > 2 else 0
        bad += -score != baloto_fitness(xs, dm, ds, X)
    print(f"Baloto adaptation: {40 - bad} of 40 parameter vectors scored identically to the transcription")

# ---------------------------------------------------------------------------
# Walk-forward
# ---------------------------------------------------------------------------

_DATA = None


def target(job):
    game, t = job
    draws = _DATA[game]
    train = draws[t - WINDOW:t]
    xs = np.arange(t - WINDOW + 1, t + 1)            # x = position in the history, 1-based
    dm = np.array([d["main"] for d in train])
    ds = np.array([d["super"] for d in train])

    def set_function(matrix):
        return np.array([baloto_fitness(xs, dm, ds, matrix[i, :]) for i in range(matrix.shape[0])])

    started = time.time()
    model = ga(function=lambda X: baloto_fitness(xs, dm, ds, X), dimension=4, variable_type='int',
               variable_boundaries=VARBOUND, algorithm_parameters=PARAMS)
    model.run(no_plot=True, disable_progress_bar=True, disable_printing=True,
              set_function=set_function, seed=t + (0 if game == "baloto" else 100000))
    solution = model.output_dict
    best = [float(v) for v in solution['variable']]
    last = solution['last_generation']['variables']
    distinct = [list(item) for item in set(tuple(row) for row in last)]
    distinct.sort()
    recommended = random.Random(t).sample(distinct, min(9, len(distinct)))

    x_next = np.array([t + 1])
    actual = draws[t]
    tickets = []
    for X in [best] + recommended:
        mains, sup, ok = baloto_tickets(x_next, X)
        tickets.append({"main": sorted(int(v) for v in mains[0]), "super": int(sup[0])} if ok[0] else None)
    fit_mains, fit_sup, _ = baloto_tickets(xs, best)
    return {
        "game": game, "t": t, "date": actual["date"], "params": best,
        "train_points": -float(solution['function']),
        "train_main_matches": int(main_matches(fit_mains, dm).sum()),
        "train_super_hits": int((fit_sup == ds).sum()),
        "distinct_last_generation": len(distinct),
        "tickets": tickets, "drawn": {"main": actual["main"], "super": actual["super"]},
        "seconds": round(time.time() - started, 2),
    }


def init(data, table_path):
    global _DATA, TABLE_PATH
    _DATA = data
    TABLE_PATH = table_path


def main():
    clone = sys.argv[1]
    if sys.argv[2] == "check":
        check(clone)
        return
    data = json.load(open(sys.argv[2]))
    out = sys.argv[3]
    jobs = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    start = int(sys.argv[5]) if len(sys.argv) > 5 else 400
    limit = int(sys.argv[6]) if len(sys.argv) > 6 else None
    table_path = out + ".table.npy"
    np.save(table_path, build_table(TABLE_SIZE))
    work = [(g, t) for g in ("baloto", "revancha") for t in range(start, len(data[g]))]
    if limit:
        work = work[:limit]
    results = []
    begun = time.time()
    with Pool(jobs, initializer=init, initargs=(data, table_path)) as pool:
        for i, row in enumerate(pool.imap_unordered(target, work, chunksize=1)):
            results.append(row)
            if (i + 1) % 50 == 0 or i + 1 == len(work):
                print(f"{i + 1}/{len(work)} targets, {time.time() - begun:.0f} s", flush=True)
                json.dump(sorted(results, key=lambda r: (r["game"], r["t"])), open(out, "w"))
    json.dump(sorted(results, key=lambda r: (r["game"], r["t"])), open(out, "w"))


if __name__ == "__main__":
    main()
