import numpy as np

def _same_last_digit_pairs(draws):
    """Mean number of same-last-digit pairs among the five numbers of a draw."""
    if not draws:
        return 0.0
    tot = 0
    for d in draws:
        c = [0] * 10
        for n in d["nums"]:
            c[n % 10] += 1
        for k in c:
            tot += k * (k - 1) // 2
    return tot / len(draws)

def _rev_to_next_baloto_overlap(draws):
    """Mean count of numbers shared by a revancha draw and the baloto draw of the next draw night."""
    by = {}
    for d in draws:
        by.setdefault(d["fecha"], {})[d["juego"]] = d["nums"]
    dates = sorted(by)
    tot = 0
    n = 0
    for a, b in zip(dates[:-1], dates[1:]):
        if "revancha" in by[a] and "baloto" in by[b]:
            tot += len(set(by[a]["revancha"]) & set(by[b]["baloto"]))
            n += 1
    return tot / n if n else 0.0

def _baloto_sb11(draws):
    """Share of baloto draws whose Super Balota is 11."""
    b = [d["sb"] for d in draws if d["juego"] == "baloto"]
    return sum(1 for s in b if s == 11) / len(b) if b else 0.0

def _block_dispersion(draws):
    """Variance, across consecutive blocks of 10 draws of one machine, of how often each number appears
    (averaged over the 43 numbers and the two machines). Lower = numbers recur more evenly than chance."""
    W = 10
    vals = []
    for g in ("baloto", "revancha"):
        rows = [d["nums"] for d in draws if d["juego"] == g]
        nb = len(rows) // W
        if nb < 2:
            continue
        X = np.zeros((nb * W, 44), dtype=np.int64)
        X[np.arange(nb * W)[:, None], np.array(rows[:nb * W])] = 1
        B = X[:, 1:].reshape(nb, W, 43).sum(axis=1)
        vals.append(float(B.var(axis=0).mean()))
    return float(sum(vals) / len(vals)) if vals else 0.0

def _sb_last_digit_match(draws):
    """Share of draws in which the Super Balota's last digit equals the last digit of at least one of the five numbers."""
    if not draws:
        return 0.0
    k = 0
    for d in draws:
        s = d["sb"] % 10
        if any(n % 10 == s for n in d["nums"]):
            k += 1
    return k / len(draws)

CLAIMS = [
    {"name": "same-last-digit-pairs",
     "what": "Numbers ending in the same digit (e.g. 2, 12, 32) come out together in one draw more often than chance.",
     "direction": "+", "stat": _same_last_digit_pairs, "p_real": 0.04},
    {"name": "revancha-to-next-baloto-repeat",
     "what": "Numbers drawn in a night's revancha reappear in the baloto draw of the following draw night less often than chance.",
     "direction": "-", "stat": _rev_to_next_baloto_overlap, "p_real": 0.03},
    {"name": "baloto-superbalota-11",
     "what": "On the baloto machine the Super Balota 11 comes out more often than 1 in 16 (a marginal bias, not a combination pattern).",
     "direction": "+", "stat": _baloto_sb11, "p_real": 0.03},
    {"name": "even-recurrence-blocks",
     "what": "Within each machine, each number's count per block of 10 draws varies less than chance (numbers recur too evenly).",
     "direction": "-", "stat": _block_dispersion, "p_real": 0.02},
    {"name": "sb-last-digit-avoids-numbers",
     "what": "The Super Balota's last digit coincides with the last digit of one of the five numbers less often than chance.",
     "direction": "-", "stat": _sb_last_digit_match, "p_real": 0.015},
]

_TICKETS = [[2, 12, 22, 32, 42], [3, 13, 23, 33, 43], [1, 11, 21, 31, 41]]   # the three complete last-digit classes
_SB_PREF = [11, 13, 7, 3, 16, 12, 4, 1, 9, 2, 10, 14, 8, 15, 6, 5]           # design-data frequency order

def pick(draws):
    """Two tickets for the night after the last draw in `draws`."""
    avoid = set()
    last_sbs = set()
    if draws:
        last = draws[-1]["fecha"]
        for d in reversed(draws):
            if d["fecha"] != last:
                break
            last_sbs.add(d["sb"])
            if d["juego"] == "revancha":
                avoid = set(d["nums"])
    order = sorted(range(3), key=lambda i: (len(avoid & set(_TICKETS[i])), i))
    out = []
    used = set()
    for i in order[:2]:
        t = _TICKETS[i]
        digit = t[0] % 10
        ok = [s for s in _SB_PREF if s not in used and s % 10 != digit]
        pref = [s for s in ok if s not in last_sbs] or ok
        sb = pref[0]
        used.add(sb)
        out.append((list(t), sb))
    return out
