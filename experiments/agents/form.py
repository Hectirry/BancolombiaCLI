#!/usr/bin/env python3
"""Recent-form ticket: EWMA crossover (fast half-life 8 nights minus slow half-life 40 nights),
appearances pooled over Baloto and Revancha. Criterion fixed BEFORE the replay was run.

score(x) = fast(x) - slow(x), where each is an exponentially weighted average of the nightly
count of x over both machines (0, 1 or 2), E <- lam*E + (1-lam)*c, lam = 2**(-1/halflife),
started at the fair rate. Highest score first; ties by higher fast, then lower number.

  python3 -I form.py <draws.json> [--mains n,n,...] [--balls s,s,...]
"""
import json, math, sys
from itertools import combinations

PATH = sys.argv[1]
H_FAST, H_SLOW = 8, 40
EXCL_BALLS = set()
EXCL_MAINS = set()
AMP_LO, AMP_HI = 24, 35
# the balls and numbers of the tickets already on record for the night:
#   python3 -I form.py draws.json --mains 3,4,5 --balls 10,3,1
for flag, target in (('--balls', EXCL_BALLS), ('--mains', EXCL_MAINS)):
    if flag in sys.argv:
        target |= {int(x) for x in sys.argv[sys.argv.index(flag) + 1].split(',') if x}

d = json.load(open(PATH))
B, R = d['baloto'], d['revancha']
N = len(B)

def rank(upto, kind):
    """Ranking of balls/numbers using nights [0, upto) only."""
    size, fair = (16, 2 / 16) if kind == 'super' else (43, 10 / 43)
    lf, ls = 2 ** (-1 / H_FAST), 2 ** (-1 / H_SLOW)
    fast = [fair] * (size + 1)
    slow = [fair] * (size + 1)
    for t in range(upto):
        c = [0] * (size + 1)
        for m in (B, R):
            if kind == 'super':
                c[m[t]['super']] += 1
            else:
                for x in m[t]['main']:
                    c[x] += 1
        for x in range(1, size + 1):
            fast[x] = lf * fast[x] + (1 - lf) * c[x]
            slow[x] = ls * slow[x] + (1 - ls) * c[x]
    order = sorted(range(1, size + 1), key=lambda x: (-(fast[x] - slow[x]), -fast[x], x))
    return order, fast, slow

def ticket():
    ob, fb, sb = rank(N, 'super')
    om, fm, sm = rank(N, 'main')
    print('last night in data:', B[-1]['date'], ' nights:', N)
    print('\nSuper Balota ranking (score = fast - slow, pooled rate per night; fair = 0.125):')
    for x in ob:
        print(f'  {x:2d}  score {fb[x]-sb[x]:+.4f}  fast {fb[x]:.4f}  slow {sb[x]:.4f}' + ('   [excluded]' if x in EXCL_BALLS else ''))
    print('\nMain ranking (fair = 0.2326):')
    for i, x in enumerate(om):
        print(f'  #{i+1:2d} {x:2d}  score {fm[x]-sm[x]:+.4f}  fast {fm[x]:.4f}  slow {sm[x]:.4f}' + ('   [excluded]' if x in EXCL_MAINS else ''))
    eb = [x for x in ob if x not in EXCL_BALLS]
    em = [x for x in om if x not in EXCL_MAINS]
    pick = None
    for combo in combinations(em, 5):  # lexicographic in rank order
        if AMP_LO <= max(combo) - min(combo) <= AMP_HI:
            pick = combo
            break
    print('\ntop five eligible (before amplitude):', em[:5], 'amplitude', max(em[:5]) - min(em[:5]))
    print('TICKET:', ' '.join(f'{x:02d}' for x in sorted(pick)), '+', f'{eb[0]:02d}', ' amplitude', max(pick) - min(pick))
    print('BACKUP BALLS:', eb[1:4])
    print('BACKUP NUMBERS:', [x for x in em if x not in pick][:6])

def replay(start=400):
    # incremental version of rank() so the replay is O(N); same arithmetic
    lf, ls = 2 ** (-1 / H_FAST), 2 ** (-1 / H_SLOW)
    st = {}
    for kind, size, fair in (('super', 16, 2 / 16), ('main', 43, 10 / 43)):
        st[kind] = ([fair] * (size + 1), [fair] * (size + 1), size)
    res = {'ballB': 0, 'ballR': 0, 'mB': 0, 'mR': 0, 'n': 0, 'm3': 0}
    balls_played = {}
    changes = 0; prev = None
    for t in range(N):
        if t >= start:
            f, s, size = st['super']
            ball = sorted(range(1, 17), key=lambda x: (-(f[x] - s[x]), -f[x], x))[0]
            f, s, size = st['main']
            five = set(sorted(range(1, 44), key=lambda x: (-(f[x] - s[x]), -f[x], x))[:5])
            res['n'] += 1
            res['ballB'] += ball == B[t]['super']
            res['ballR'] += ball == R[t]['super']
            mb = len(five & set(B[t]['main'])); mr = len(five & set(R[t]['main']))
            res['mB'] += mb; res['mR'] += mr
            res['m3'] += (mb >= 3) + (mr >= 3)
            balls_played[ball] = balls_played.get(ball, 0) + 1
            if prev is not None and prev != ball: changes += 1
            prev = ball
        for kind in ('super', 'main'):
            f, s, size = st[kind]
            c = [0] * (size + 1)
            for m in (B, R):
                if kind == 'super': c[m[t]['super']] += 1
                else:
                    for x in m[t]['main']: c[x] += 1
            for x in range(1, size + 1):
                f[x] = lf * f[x] + (1 - lf) * c[x]
                s[x] = ls * s[x] + (1 - ls) * c[x]
    n = res['n']
    print(f'\nREPLAY: nights {start+1}..{N} = {n} nights ({B[start]["date"]} to {B[-1]["date"]})')
    def zb(h, trials):
        e = trials / 16; sd = math.sqrt(trials * (1 / 16) * (15 / 16))
        return f'{h} hits vs {e:.2f} expected, z = {(h-e)/sd:+.2f}'
    print('  ball, Baloto  :', zb(res['ballB'], n))
    print('  ball, Revancha:', zb(res['ballR'], n))
    print('  ball, both    :', zb(res['ballB'] + res['ballR'], 2 * n))
    var = 5 * (5 / 43) * (38 / 43) * (38 / 42)
    def zm(tot, trials):
        mean = tot / trials
        return f'{mean:.4f} matches/draw vs 0.5814, z = {(mean-25/43)/math.sqrt(var/trials):+.2f}  (total {tot} over {trials} draws)'
    print('  mains, Baloto  :', zm(res['mB'], n))
    print('  mains, Revancha:', zm(res['mR'], n))
    print('  mains, both    :', zm(res['mB'] + res['mR'], 2 * n))
    print('  draws with >=3 main matches:', res['m3'], 'vs', f'{2*n*7221/962598:.1f} expected')
    print('  ball changed on', changes, 'of', n - 1, 'consecutive nights; distinct balls played:', dict(sorted(balls_played.items())))

if __name__ == '__main__':
    ticket()
    replay()
