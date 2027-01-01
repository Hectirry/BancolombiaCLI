import numpy as np

def _sb11_baloto(draws):
    b = [d for d in draws if d["juego"] == "baloto"]
    if not b:
        return 0.0
    return sum(1 for d in b if d["sb"] == 11) / float(len(b))

def _same_last_digit_pairs(draws):
    if not draws:
        return 0.0
    tot = 0
    for d in draws:
        c = [0] * 10
        for n in d["nums"]:
            c[n % 10] += 1
        tot += sum(k * (k - 1) // 2 for k in c)
    return tot / float(len(draws))

def _baloto_vs_prev_revancha(draws):
    bal, rev = {}, {}
    for d in draws:
        (bal if d["juego"] == "baloto" else rev)[d["fecha"]] = d["nums"]
    dates = sorted(set(bal) | set(rev))
    tot, n = 0, 0
    for prev, cur in zip(dates, dates[1:]):
        if prev in rev and cur in bal:
            tot += len(set(rev[prev]) & set(bal[cur]))
            n += 1
    return tot / float(n) if n else 0.0

def _cold_38_17(draws):
    if not draws:
        return 0.0
    return sum((38 in d["nums"]) + (17 in d["nums"]) for d in draws) / float(len(draws))

def _anti_repeat_32(draws):
    n = len(draws)
    if n < 2:
        return 0.0
    M = np.zeros((n, 43), dtype=np.int32)
    for i, d in enumerate(draws):
        for x in d["nums"]:
            M[i, x - 1] = 1
    tot, pairs = 0, 0
    for lag in range(1, min(32, n - 1) + 1):
        tot += int((M[lag:] * M[:-lag]).sum())
        pairs += n - lag
    return tot / float(pairs)

CLAIMS = [
    {"name": "sb11-baloto", "what": "Super Balota 11 comes out more often than 1 in 16 on the baloto machine.",
     "direction": "+", "stat": _sb11_baloto, "p_real": 0.08},
    {"name": "same-last-digit-pairs", "what": "A draw holds more pairs of numbers sharing a last digit (10/20/30 apart, same rack column) than a fair draw.",
     "direction": "+", "stat": _same_last_digit_pairs, "p_real": 0.05},
    {"name": "baloto-avoids-prev-revancha", "what": "Tonight's baloto shares fewer numbers with the previous night's revancha than chance (25/43).",
     "direction": "-", "stat": _baloto_vs_prev_revancha, "p_real": 0.05},
    {"name": "cold-38-17", "what": "Numbers 38 and 17 appear less often than 5/43 each, on both machines.",
     "direction": "-", "stat": _cold_38_17, "p_real": 0.04},
    {"name": "anti-repeat-32", "what": "Each draw shares fewer numbers with the 32 draws before it (both machines interleaved) than chance: frequencies are too even.",
     "direction": "-", "stat": _anti_repeat_32, "p_real": 0.03},
]

_FAMILIES = [[1, 11, 21, 31, 41], [2, 12, 22, 32, 42], [3, 13, 23, 33, 43]]

def pick(draws):
    """Two tickets for the night after the last draw in `draws`."""
    # Super Balota: the two most frequent over both machines (11 first on the design data).
    sbc = [0] * 17
    for d in draws:
        sbc[d["sb"]] += 1
    order = sorted(range(1, 17), key=lambda s: (-sbc[s], abs(s - 11), s))
    sb1, sb2 = order[0], order[1]
    # Main numbers: two of the three five-number same-last-digit families, preferring the
    # families with fewest numbers in the previous night's revancha, then fewest recent hits.
    last_rev = set()
    for d in reversed(draws):
        if d["juego"] == "revancha":
            last_rev = set(d["nums"])
            break
    recent = [0] * 44
    for d in draws[-32:]:
        for x in d["nums"]:
            recent[x] += 1
    total = [0] * 44
    for d in draws:
        for x in d["nums"]:
            total[x] += 1
    def score(i):
        f = _FAMILIES[i]
        return (len(last_rev & set(f)), sum(recent[x] for x in f), -sum(total[x] for x in f), i)
    fam = sorted(range(3), key=score)
    return [(list(_FAMILIES[fam[0]]), sb1), (list(_FAMILIES[fam[1]]), sb2)]
