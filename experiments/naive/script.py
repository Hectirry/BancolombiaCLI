#!/usr/bin/env python3
"""Baloto: two tickets (both played with Revancha) for the next draw night.

Usage: script.py <csv path>      (csv: fecha,juego,n1..n5,superbalota)

1. Evidence gate. The history is used ONLY if it is credibly non-uniform:
   chi-square test of the pooled frequencies (all draws, and the most recent
   500 draws) at a family-wise 0.1% level, separately for the main numbers
   and for the Super Balota. If a gate opens, the most frequent numbers of
   the window that opened it are played.
2. Otherwise history gets zero weight and the pair is built for coverage and
   for not sharing prizes: two different Super Balotas, ten different main
   numbers, all above 31 (never a day of the month), no obvious pattern.
   Which of those equally good pairs is played is decided by a SHA-256 hash
   of the history: deterministic, and impossible to cherry-pick.
"""
import csv
import hashlib
import sys

N_MAIN, K_MAIN, N_SB = 43, 5, 16
MIN_DRAWS = 200            # below this the chi-square gate is not evaluated
WINDOW = 500               # the "recent" window, in draws
CRIT_MAIN = 78.820         # chi-square upper 0.0005 point, 42 d.f.
CRIT_SB = 39.719           # chi-square upper 0.0005 point, 15 d.f.
UNPOPULAR = list(range(32, N_MAIN + 1))   # cannot be read as a calendar day


def read_draws(path):
    draws = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            try:
                nums = sorted(int(row["n%d" % i]) for i in range(1, 6))
                sb = int(row["superbalota"])
                fecha = row["fecha"].strip()
            except (KeyError, ValueError, TypeError, AttributeError):
                continue
            if len(set(nums)) == 5 and 1 <= nums[0] and nums[4] <= N_MAIN and 1 <= sb <= N_SB:
                draws.append((fecha, nums, sb))
    draws.sort(key=lambda d: d[0])          # stable: keeps same-night order
    return draws


def main_counts(draws):
    c = [0] * (N_MAIN + 1)
    for _, nums, _ in draws:
        for x in nums:
            c[x] += 1
    e = len(draws) * K_MAIN / N_MAIN
    # (N-1)/(N-K) corrects for drawing without replacement -> chi2 with 42 d.f.
    stat = sum((c[j] - e) ** 2 for j in range(1, N_MAIN + 1)) / e * (N_MAIN - 1) / (N_MAIN - K_MAIN)
    return stat, c


def sb_counts(draws):
    c = [0] * (N_SB + 1)
    for _, _, sb in draws:
        c[sb] += 1
    e = len(draws) / N_SB
    stat = sum((c[j] - e) ** 2 for j in range(1, N_SB + 1)) / e
    return stat, c


def gate(draws, counter, crit):
    """Counts of the first window (recent, then all) whose chi-square passes."""
    if len(draws) < MIN_DRAWS:
        return None
    windows = [draws[-WINDOW:], draws] if len(draws) > WINDOW else [draws]
    for w in windows:
        stat, c = counter(w)
        if stat > crit:
            return c
    return None


def hash_stream(key):
    block = 0
    while True:
        h = hashlib.sha256(("%s|%d" % (key, block)).encode("utf-8")).digest()
        for i in range(0, 32, 4):
            yield int.from_bytes(h[i:i + 4], "big")
        block += 1


def shuffled(items, stream):
    a = list(items)
    for i in range(len(a) - 1, 0, -1):
        j = next(stream) % (i + 1)
        a[i], a[j] = a[j], a[i]
    return a


def patterned(t):
    """Arithmetic progression, or four or more consecutive numbers."""
    d = [t[i + 1] - t[i] for i in range(4)]
    if len(set(d)) == 1:
        return True
    run = best = 1
    for x in d:
        run = run + 1 if x == 1 else 1
        best = max(best, run)
    return best >= 4


def pick(draws):
    key = "%s|%d" % (draws[-1][0] if draws else "", len(draws))
    stream = hash_stream(key)

    c = gate(draws, main_counts, CRIT_MAIN)
    if c is not None:                       # credible bias: play the frequent numbers
        top = sorted(range(1, N_MAIN + 1), key=lambda j: (-c[j], -j))[:10]
        a, b = sorted(top[:5]), sorted(top[5:])
    else:                                   # no information: unpopular, unpatterned
        while True:
            s = shuffled(UNPOPULAR, stream)
            a, b = sorted(s[:5]), sorted(s[5:10])
            if not patterned(a) and not patterned(b):
                break

    c = gate(draws, sb_counts, CRIT_SB)
    if c is not None:
        sbs = sorted(range(1, N_SB + 1), key=lambda j: (-c[j], j))[:2]
    else:
        sbs = shuffled(range(1, N_SB + 1), stream)[:2]
    return [(a, sbs[0]), (b, sbs[1])]


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: script.py <csv path>")
    for nums, sb in pick(read_draws(sys.argv[1])):
        print("%s + %d" % (" ".join(str(x) for x in nums), sb))


if __name__ == "__main__":
    main()
