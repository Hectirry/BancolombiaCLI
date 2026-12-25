"""Researcher M - latent ball-set tests (mixture of multinomials), design nights only.
A ball set with a defect, chosen at random each night, cannot be seen in the pooled
counts but leaves two traces: numbers of the same set co-occur within a draw (pair
dispersion, mixture likelihood), and, if the set persists or rotates, the class of
consecutive nights is correlated. Null: fair-machine Monte Carlo / permutation of nights."""
import json, sys
import numpy as np
import model

DESIGN = '/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json'
rng = np.random.default_rng(859)
d = json.load(open(DESIGN))
dates, data = model.parse(d)
T = len(dates)
NSIM = 120


def fair(T):
    X = np.zeros((T, 43))
    idx = np.argsort(rng.random((T, 43)), axis=1)[:, :5]
    X[np.arange(T)[:, None], idx] = 1
    return X


def em(X, K, iters=120, restarts=4, seed=0):
    r = np.random.default_rng(seed)
    n, J = X.shape
    best, bestR = -np.inf, None
    for _ in range(restarts):
        theta = r.dirichlet(np.ones(J) * 30, size=K)
        pi = np.ones(K) / K
        for _ in range(iters):
            ll = X @ np.log(theta).T + np.log(pi)
            mx = ll.max(1, keepdims=True)
            lse = mx[:, 0] + np.log(np.exp(ll - mx).sum(1))
            R = np.exp(ll - lse[:, None])
            pi = np.clip(R.mean(0), 1e-6, None)
            pi /= pi.sum()
            theta = R.T @ X + 1e-2
            theta /= theta.sum(1, keepdims=True)
        if lse.sum() > best:
            best, bestR = lse.sum(), R
    q = X.mean(0) / X.sum(1).mean()
    ll1 = (X @ np.log(q)).sum()
    return best - ll1, bestR


def pairdisp(X):
    C = X.T @ X
    iu = np.triu_indices(X.shape[1], 1)
    c = C[iu]
    e = c.mean()
    return ((c - e) ** 2 / e).sum()


# fair nulls (machine independent)
print('simulating fair nulls ...', file=sys.stderr)
null = dict(pair=[], lr2=[], lr3=[], lrj=[])
for s in range(NSIM):
    Xa, Xb = fair(T), fair(T)
    null['pair'].append(pairdisp(Xa))
    null['lr2'].append(em(Xa, 2, seed=s)[0])
    null['lr3'].append(em(Xa, 3, seed=s)[0])
    null['lrj'].append(em(np.hstack([Xa, Xb]), 2, seed=s)[0])
for _ in range(880):
    null['pair'].append(pairdisp(fair(T)))
null = {k: np.array(v) for k, v in null.items()}


def rep(name, obs, nl):
    p_hi = (1 + (nl >= obs).sum()) / (len(nl) + 1)
    p_lo = (1 + (nl <= obs).sum()) / (len(nl) + 1)
    print(f'{name:<52s} obs {obs:9.2f} fair mean {nl.mean():9.2f} sd {nl.std():6.2f} z {(obs - nl.mean()) / nl.std():+5.2f} p_hi {p_hi:.4f} p_lo {p_lo:.4f}')


R2 = {}
for m in model.MACHINES:
    X = data[m][2]
    rep(f'{m}: pair co-occurrence dispersion (903 pairs)', pairdisp(X), null['pair'])
    lr2, R2[m] = em(X, 2, seed=1000)
    rep(f'{m}: 2 ball sets (mixture LR, nats)', lr2, null['lr2'])
    lr3, _ = em(X, 3, seed=1000)
    rep(f'{m}: 3 ball sets (mixture LR, nats)', lr3, null['lr3'])
lrj, Rj = em(np.hstack([data['baloto'][2], data['revancha'][2]]), 2, seed=1000)
rep('both machines share the night\'s set (joint LR, nats)', lrj, null['lrj'])

# assignment structure of the fitted classes: Markov (autocorrelation), periodic (periodogram), shared
print('-- structure of the fitted class of each night (permutation of nights, 2000)')


def acf_q(r, L=12):
    x = r - r.mean()
    den = (x * x).sum()
    rho = np.array([(x[:-l] * x[l:]).sum() / den for l in range(1, L + 1)])
    return len(r) * (rho ** 2).sum(), rho[0]


def fisher_g(r):
    x = r - r.mean()
    P = np.abs(np.fft.rfft(x))[1:] ** 2
    return P.max() / P.sum(), len(x) / (1 + int(np.argmax(P)))


series = {'baloto': R2['baloto'][:, 0], 'revancha': R2['revancha'][:, 0], 'joint': Rj[:, 0]}
for nm, r in series.items():
    q0, rho1 = acf_q(r)
    g0, per = fisher_g(r)
    nq, ng, nr = [], [], []
    for _ in range(2000):
        rp = rng.permutation(r)
        a, b = acf_q(rp)
        nq.append(a)
        nr.append(abs(b))
        ng.append(fisher_g(rp)[0])
    nq, ng, nr = np.array(nq), np.array(ng), np.array(nr)
    print(f'{nm:<9s} class sd {r.std():.3f} | Box-Pierce(12) {q0:6.2f} p {(1 + (nq >= q0).sum()) / 2001:.4f} | lag-1 rho {rho1:+.3f} p {(1 + (nr >= abs(rho1)).sum()) / 2001:.4f} | '
          f'Fisher g {g0:.4f} (period {per:.1f} nights) p {(1 + (ng >= g0).sum()) / 2001:.4f}')
a, b = series['baloto'], series['revancha']
for lag, nm in ((0, 'B class t vs R class t'), (1, 'B class t vs R class t+1'), (-1, 'R class t vs B class t+1')):
    if lag == 0:
        x, y = a, b
    elif lag == 1:
        x, y = a[:-1], b[1:]
    else:
        x, y = b[:-1], a[1:]
    c0 = abs(np.corrcoef(x, y)[0, 1])
    nc = np.array([abs(np.corrcoef(x, rng.permutation(y))[0, 1]) for _ in range(2000)])
    print(f'{nm:<28s} |corr| {c0:.3f} p {(1 + (nc >= c0).sum()) / 2001:.4f}')
print('statistics in this file: 7 likelihood/dispersion (two-sided) + 9 structure + 3 cross = 19')
