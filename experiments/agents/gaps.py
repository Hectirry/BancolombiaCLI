"""Gaps-and-returns ticket: empirical return hazard at the current absence.

Criterion (fixed before the replay was run):
  For an item x (main number or Super Balota) on one machine, with draws 0..N-1:
    waits   = differences between consecutive appearance indices of x
    e       = N - (index of x's last appearance)   (1 = it came out last draw)
    k       = number of past waits equal to e      (absences this long that ended right now)
    n       = number of past waits >= e            (absences that got this long)
    hazard  = (k + p0*M) / (n + M),  M = 20, p0 = 5/43 (mains) or 1/16 (ball)
  score(x) = hazard on Baloto + hazard on Revancha (the ticket plays both draws).
  Ball: highest score. Mains: the five with the highest total score.
  Ties: longer summed absence first, then the lower number.

  python3 -I gaps.py <draws.json> [--mains n,n,...] [--balls s,s,...]
"""
import json, math, sys
from itertools import combinations

M = 20.0
D = json.load(open(sys.argv[1]))
B, R = D["baloto"], D["revancha"]
N = len(B)

def hazard(seq_sets, x, upto, p0):
    """seq_sets: list of sets (items drawn each night); uses nights [0, upto)."""
    idx = [i for i in range(upto) if x in seq_sets[i]]
    if not idx:
        return p0, upto + 1
    waits = [b - a for a, b in zip(idx, idx[1:])]
    e = upto - idx[-1]
    k = sum(1 for w in waits if w == e)
    n = sum(1 for w in waits if w >= e)
    return (k + p0 * M) / (n + M), e

mainB = [set(d["main"]) for d in B]; mainR = [set(d["main"]) for d in R]
supB = [{d["super"]} for d in B];     supR = [{d["super"]} for d in R]

def ranking(setsB, setsR, universe, upto, p0):
    rows = []
    for x in universe:
        hb, eb = hazard(setsB, x, upto, p0)
        hr, er = hazard(setsR, x, upto, p0)
        rows.append((-(hb + hr), -(eb + er), x, hb, hr, eb, er))
    rows.sort()
    return rows

# ---------- ticket for the next draw ----------
EXB, EXM = set(), set()      # the balls and numbers of the tickets already on record for the night
for flag, target in (("--balls", EXB), ("--mains", EXM)):
    if flag in sys.argv:
        target |= {int(x) for x in sys.argv[sys.argv.index(flag) + 1].split(",") if x}
rb = ranking(supB, supR, range(1, 17), N, 1 / 16)
rm = ranking(mainB, mainR, range(1, 44), N, 5 / 43)
print("BALLS (score, ball, hazB, hazR, absB, absR)   baseline sum = %.4f" % (2 / 16))
for r in rb:
    print("  %s%2d  score %.4f  hB %.4f hR %.4f  absent B %3d R %3d" % ("x " if r[2] in EXB else "  ", r[2], -r[0], r[3], r[4], r[5], r[6]))
print("MAINS   baseline sum = %.4f" % (10 / 43))
for r in rm:
    print("  %s%2d  score %.4f  hB %.4f hR %.4f  absent B %3d R %3d" % ("x " if r[2] in EXM else "  ", r[2], -r[0], r[3], r[4], r[5], r[6]))

okb = [r[2] for r in rb if r[2] not in EXB]
okm = [r for r in rm if r[2] not in EXM]
sc = {r[2]: -r[0] for r in okm}
order = [r[2] for r in okm]
# best 5-subset by total score with amplitude 24..35 (ties: earlier in ranking)
best = None
for c in combinations(order, 5):
    if 24 <= max(c) - min(c) <= 35:
        key = (-sum(sc[x] for x in c), [order.index(x) for x in c])
        if best is None or key < best[0]:
            best = (key, c)
tick = sorted(best[1])
print("\nunconstrained top-5 allowed:", sorted(order[:5]), "amplitude", max(order[:5]) - min(order[:5]))
print("TICKET: %s + %02d   amplitude %d" % (" ".join("%02d" % x for x in tick), okb[0], tick[-1] - tick[0]))
print("BACKUP BALLS:", okb[1:4])
print("BACKUP NUMBERS:", [x for x in order if x not in tick][:6])

# ---------- walk-forward replay, nights 401.. ----------
hitB = hitR = 0; mB = mR = 0; nights = 0
ballpicks = {}
for t in range(400, N):
    b = ranking(supB, supR, range(1, 17), t, 1 / 16)[0][2]
    five = {r[2] for r in ranking(mainB, mainR, range(1, 44), t, 5 / 43)[:5]}
    hitB += b == B[t]["super"]; hitR += b == R[t]["super"]
    mB += len(five & mainB[t]); mR += len(five & mainR[t])
    ballpicks[b] = ballpicks.get(b, 0) + 1
    nights += 1
def zball(h, n): return (h - n / 16) / math.sqrt(n * (1 / 16) * (15 / 16))
sd1 = math.sqrt(5 * (5 / 43) * (38 / 43) * (38 / 42))
def zmain(tot, n): return (tot / n - 25 / 43) / (sd1 / math.sqrt(n))
print("\nREPLAY nights:", nights)
print("ball  Baloto   %d vs %.2f  z %+.2f" % (hitB, nights / 16, zball(hitB, nights)))
print("ball  Revancha %d vs %.2f  z %+.2f" % (hitR, nights / 16, zball(hitR, nights)))
print("ball  both     %d vs %.2f  z %+.2f" % (hitB + hitR, 2 * nights / 16, zball(hitB + hitR, 2 * nights)))
print("mains Baloto   %.4f  z %+.2f" % (mB / nights, zmain(mB, nights)))
print("mains Revancha %.4f  z %+.2f" % (mR / nights, zmain(mR, nights)))
print("mains both     %.4f  z %+.2f" % ((mB + mR) / (2 * nights), zmain(mB + mR, 2 * nights)))
print("distinct balls picked in replay:", len(ballpicks), sorted(ballpicks.items()))
