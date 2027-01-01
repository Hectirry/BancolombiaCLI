"""Researcher M - conditional tests of a physical cause, design nights only.
Every statistic is calibrated by permuting nights (exchangeability null) or by
fair-machine Monte Carlo. Output: one line per test, then a count."""
import json, sys, datetime
import numpy as np

DESIGN = '/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json'
NPERM = 2000
rng = np.random.default_rng(20260107)
d = json.load(open(DESIGN))
T = len(d['baloto'])
dates = [datetime.date.fromisoformat(r['date']) for r in d['baloto']]


def load(m):
    rows = d[m]
    ball = np.array([r['super'] for r in rows]) - 1
    X = np.zeros((T, 43))
    for i, r in enumerate(rows):
        X[i, np.array(r['main']) - 1] = 1
    return ball, X


def onehot(lab, L=None):
    lab = np.asarray(lab)
    L = L or lab.max() + 1
    G = np.zeros((len(lab), L))
    G[np.arange(len(lab)), lab] = 1
    return G[:, G.sum(0) > 0]


BALL, MAIN = {}, {}
for m in ('baloto', 'revancha'):
    b, X = load(m)
    BALL[m] = onehot(b, 16)
    MAIN[m] = X

RESULTS = []


def perm_test(name, G, Y, nperm=NPERM):
    """chi2 of the G x Y table and the max |standardised cell|, permutation null."""
    n = len(Y)
    E = np.outer(G.sum(0), Y.sum(0)) / n
    E[E == 0] = np.nan

    def stats(Yp):
        R = (G.T @ Yp - E) / np.sqrt(E)
        return np.nansum(R * R), np.nanmax(np.abs(R))

    c0, m0 = stats(Y)
    nc = np.empty(nperm)
    nm = np.empty(nperm)
    for i in range(nperm):
        nc[i], nm[i] = stats(Y[rng.permutation(n)])
    res = dict(name=name, chi2=c0, null_mean=nc.mean(), z=(c0 - nc.mean()) / nc.std(),
               p_hi=(1 + (nc >= c0).sum()) / (nperm + 1), p_lo=(1 + (nc <= c0).sum()) / (nperm + 1),
               maxcell=m0, p_maxcell=(1 + (nm >= m0).sum()) / (nperm + 1))
    RESULTS.append(res)
    return res, nc


def show(r):
    print(f"{r['name']:<46s} chi2 {r['chi2']:8.1f} null {r['null_mean']:8.1f} z {r['z']:+5.2f} "
          f"p_hi {r['p_hi']:.4f} p_lo {r['p_lo']:.4f} | maxcell {r['maxcell']:.2f} p {r['p_maxcell']:.4f}")
    sys.stdout.flush()


# ---------------- 1. calendar ----------------
wd = np.array([{0: 0, 2: 1, 5: 2}[x.weekday()] for x in dates])
month = np.array([x.month - 1 for x in dates])
year = np.array([min(x.year, 2025) - 2018 for x in dates])
era = np.arange(T) // 100
gap = np.array([4] + [min((dates[i] - dates[i - 1]).days, 4) for i in range(1, T)]) - 2
CAL = dict(weekday=wd, month=month, year=year, era100=era, gapdays=gap)
print('== 1. calendar')
for m in ('baloto', 'revancha'):
    for tgt, Y in (('ball', BALL[m]), ('mains', MAIN[m])):
        for cn, lab in CAL.items():
            r, _ = perm_test(f'cal {m} {tgt} ~ {cn}', onehot(lab), Y)
            show(r)

# ---------------- 2. rotation: index mod k ----------------
print('== 2. rotation mod k')
for m in ('baloto', 'revancha'):
    for tgt, Y in (('ball', BALL[m]), ('mains', MAIN[m])):
        zs, nulls = [], []
        # same permutations for every k so the omnibus max is calibrated
        perms = [rng.permutation(T) for _ in range(NPERM)]
        for k in range(2, 13):
            G = onehot(np.arange(T) % k)
            E = np.outer(G.sum(0), Y.sum(0)) / T

            def st(Yp):
                R = (G.T @ Yp - E) / np.sqrt(E)
                return (R * R).sum(), np.abs(R).max()
            c0, m0 = st(Y)
            nn = np.array([st(Y[p]) for p in perms])
            nc, nm = nn[:, 0], nn[:, 1]
            r = dict(name=f'rot {m} {tgt} ~ idx mod {k}', chi2=c0, null_mean=nc.mean(),
                     z=(c0 - nc.mean()) / nc.std(), p_hi=(1 + (nc >= c0).sum()) / (NPERM + 1),
                     p_lo=(1 + (nc <= c0).sum()) / (NPERM + 1), maxcell=m0,
                     p_maxcell=(1 + (nm >= m0).sum()) / (NPERM + 1))
            RESULTS.append(r)
            show(r)
            zs.append(r['z'])
            nulls.append((nc - nc.mean()) / nc.std())
        nz = np.max(np.array(nulls), axis=0)
        p = (1 + (nz >= max(zs)).sum()) / (NPERM + 1)
        print(f'   OMNIBUS rot {m} {tgt}: max z over k=2..12 = {max(zs):+.2f} (k={2 + int(np.argmax(zs))}), p = {p:.4f}')
        RESULTS.append(dict(name=f'rot-omnibus {m} {tgt}', p_hi=p, p_lo=1 - p, p_maxcell=1.0, z=max(zs)))

# ---------------- 3. cross machine / cross lag ----------------
print('== 3. cross-machine, cross-lag')
B, R_ = 'baloto', 'revancha'
pairs_ball = [('B ball t  x R ball t', BALL[B], BALL[R_], 0), ('B ball t  x R ball t+1', BALL[B], BALL[R_], 1),
              ('R ball t  x B ball t+1', BALL[R_], BALL[B], 1), ('B ball t  x B ball t+1', BALL[B], BALL[B], 1),
              ('R ball t  x R ball t+1', BALL[R_], BALL[R_], 1)]
for nm, A, C, lag in pairs_ball:
    G, Y = (A, C) if lag == 0 else (A[:-lag], C[lag:])
    r, _ = perm_test('x ' + nm, G, Y)
    same = (G * Y).sum()
    n = len(G)
    ps = (G.mean(0) * Y.mean(0)).sum()
    r['extra'] = f'same ball {int(same)} vs {n * ps:.1f} (z {(same - n * ps) / np.sqrt(n * ps * (1 - ps)):+.2f})'
    show(r)
    print('      ', r['extra'])
    RESULTS.append(dict(name='same-ball ' + nm, p_hi=1, p_lo=1, p_maxcell=1, z=(same - n * ps) / np.sqrt(n * ps * (1 - ps))))
pairs_main = [('B mains t x R mains t', MAIN[B], MAIN[R_], 0), ('B mains t x R mains t+1', MAIN[B], MAIN[R_], 1),
              ('R mains t x B mains t+1', MAIN[R_], MAIN[B], 1), ('B mains t x B mains t+1', MAIN[B], MAIN[B], 1),
              ('R mains t x R mains t+1', MAIN[R_], MAIN[R_], 1), ('B mains t x B mains t+2', MAIN[B], MAIN[B], 2),
              ('R mains t x R mains t+2', MAIN[R_], MAIN[R_], 2), ('B mains t x B mains t+3', MAIN[B], MAIN[B], 3),
              ('R mains t x R mains t+3', MAIN[R_], MAIN[R_], 3)]
for nm, A, C, lag in pairs_main:
    G, Y = (A, C) if lag == 0 else (A[:-lag], C[lag:])
    r, _ = perm_test('x ' + nm, G, Y, nperm=1000)
    ov = (G * Y).sum(1)
    z = (ov.mean() - 25 / 43) / np.sqrt(0.46485 / len(ov))
    show(r)
    print(f'       overlap {ov.mean():.4f} vs 0.5814 (z {z:+.2f})')
    RESULTS.append(dict(name='overlap ' + nm, p_hi=1, p_lo=1, p_maxcell=1, z=z))
pairs_mb = [('B ball t  x B mains t', BALL[B], MAIN[B], 0), ('R ball t  x R mains t', BALL[R_], MAIN[R_], 0),
            ('B ball t  x R mains t', BALL[B], MAIN[R_], 0), ('R ball t  x B mains t', BALL[R_], MAIN[B], 0),
            ('B ball t  x B mains t+1', BALL[B], MAIN[B], 1), ('R ball t  x R mains t+1', BALL[R_], MAIN[R_], 1),
            ('B mains t x B ball t+1', MAIN[B], BALL[B], 1), ('R mains t x R ball t+1', MAIN[R_], BALL[R_], 1),
            ('B mains t x R ball t+1', MAIN[B], BALL[R_], 1), ('R mains t x B ball t+1', MAIN[R_], BALL[B], 1)]
for nm, A, C, lag in pairs_mb:
    G, Y = (A, C) if lag == 0 else (A[:-lag], C[lag:])
    r, _ = perm_test('x ' + nm, G, Y)
    show(r)
for m in (B, R_):
    hit = (BALL[m] * MAIN[m][:, :16]).sum()
    e = T * 5 / 43
    z = (hit - e) / np.sqrt(T * 5 / 43 * 38 / 43)
    print(f'   {m}: ball number also among its mains {int(hit)} vs {e:.1f} (z {z:+.2f})')
    RESULTS.append(dict(name=f'ball-in-mains {m}', p_hi=1, p_lo=1, p_maxcell=1, z=z))

# ---------------- 4. drift ----------------
print('== 4. drift')
tt = np.arange(T) - (T - 1) / 2
for m in (B, R_):
    for tgt, Y in (('ball', BALL[m]), ('mains', MAIN[m])):
        q = Y.mean(0)
        half = np.arange(T) < T // 2

        def st(Yp):
            trend = ((tt @ Yp) ** 2 / ((tt ** 2).sum() * q * (1 - q))).sum()
            D = np.cumsum(Yp - q, axis=0)
            cus = (np.abs(D).max(0) / np.sqrt(T * q * (1 - q))).max()
            a = Yp[half].sum(0) - half.sum() * q
            b = Yp[~half].sum(0) - (~half).sum() * q
            # deviations measured against the uniform rate, so the two halves are independent under H0
            u = Yp.shape[1]
            qa = Yp[half].sum() / u
            qb = Yp[~half].sum() / u
            c = np.corrcoef(Yp[half].sum(0) - qa, Yp[~half].sum(0) - qb)[0, 1]
            return trend, cus, c
        o = np.array(st(Y))
        nn = np.array([st(Y[rng.permutation(T)]) for _ in range(NPERM)])
        for i, sn in enumerate(('trend sum z^2', 'max CUSUM', 'split-half corr')):
            p_hi = (1 + (nn[:, i] >= o[i]).sum()) / (NPERM + 1)
            p_lo = (1 + (nn[:, i] <= o[i]).sum()) / (NPERM + 1)
            z = (o[i] - nn[:, i].mean()) / nn[:, i].std()
            print(f'drift {m} {tgt} {sn:<16s} obs {o[i]:8.3f} null {nn[:, i].mean():8.3f} z {z:+5.2f} p_hi {p_hi:.4f} p_lo {p_lo:.4f}')
            RESULTS.append(dict(name=f'drift {m} {tgt} {sn}', p_hi=p_hi, p_lo=p_lo, p_maxcell=1, z=z))
# split-half corr against a fair MC (permutation keeps the pooled counts fixed, which forces a negative corr)
print('   split-half correlation against fair-machine Monte Carlo (pooled counts NOT held fixed):')
h = T // 2


def shc(Y):
    return np.corrcoef(Y[:h].sum(0), Y[h:].sum(0))[0, 1]


fair_main = []
fair_ball = []
for _ in range(2000):
    Xs = np.zeros((T, 43))
    idx = np.argsort(rng.random((T, 43)), axis=1)[:, :5]
    Xs[np.arange(T)[:, None], idx] = 1
    fair_main.append(shc(Xs))
    fair_ball.append(shc(onehot(rng.integers(0, 16, T), 16)))
fair_main, fair_ball = np.array(fair_main), np.array(fair_ball)
for m in (B, R_):
    for tgt, Y, f in (('ball', BALL[m], fair_ball), ('mains', MAIN[m], fair_main)):
        c = shc(Y)
        print(f'   {m} {tgt}: corr {c:+.3f}; fair mean {f.mean():+.3f} sd {f.std():.3f}; P(fair <= obs) {(1 + (f <= c).sum()) / 2001:.4f}')
        RESULTS.append(dict(name=f'split-half-fairMC {m} {tgt}', p_hi=(1 + (f >= c).sum()) / 2001, p_lo=(1 + (f <= c).sum()) / 2001, p_maxcell=1, z=(c - f.mean()) / f.std()))

# ---------------- summary ----------------
n_stats = 0
small = []
for r in RESULTS:
    for key in ('p_hi', 'p_lo', 'p_maxcell'):
        if key in r and r[key] < 1:
            n_stats += 1
            if r[key] < 0.01:
                small.append((r[key], key, r['name']))
    if abs(r.get('z', 0)) > 2.58 and r.get('p_hi', 1) == 1:
        small.append((r['z'], 'z', r['name']))
print(f'\nSTATISTICS COUNTED (one-sided p-values + z-only tests): {n_stats} + {sum(1 for r in RESULTS if r.get("p_hi", 0) == 1)}')
print('p < 0.01 or |z| > 2.58:')
for s in sorted(small):
    print('   ', s)
json.dump(RESULTS, open('/tmp/claude-0/s/310785808759/scratchpad/challenge/M/tests_results.json', 'w'), default=float)
