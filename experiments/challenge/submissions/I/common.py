"""Researcher I — information theory and symbolic dynamics.

Every predictor here is ONLINE: the distribution it gives for night t is a function of
nights < t only.  One pass therefore yields both the walk-forward record and the forecast
for the next night, so the validation and predict.py are the same code path.
"""
import json
import math
import numpy as np

A_BALL = 16
N_MAIN = 43
LOG_HALF = math.log(0.5)


def load(path):
    d = json.load(open(path))
    out = {}
    for m in ("baloto", "revancha"):
        balls = np.array([x["super"] - 1 for x in d[m]], dtype=np.int64)
        mains = np.array([sorted(x["main"]) for x in d[m]], dtype=np.int64) - 1
        X = np.zeros((len(balls), N_MAIN), dtype=np.int64)
        X[np.arange(len(balls))[:, None], mains] = 1
        out[m] = {"balls": balls, "mains": mains, "X": X}
    return out


# ----------------------------------------------------------------------------------------
# Sequential m-ary context-tree weighting with an arbitrary side-information context.
# ----------------------------------------------------------------------------------------
class SeqCTW:
    """CTW (Willems-Shtarkov-Tjalkens) for an A-ary target; the context is any tuple of D
    symbols, most relevant first.  KT (Dirichlet 1/2) estimator in every node."""

    def __init__(self, A, D):
        self.A, self.D = A, D
        self.nodes = {}

    def _node(self, key):
        nd = self.nodes.get(key)
        if nd is None:
            # counts, n, logPe, logPw, childsum
            nd = [np.zeros(self.A), 0.0, 0.0, 0.0, 0.0]
            self.nodes[key] = nd
        return nd

    def predict(self, ctx):
        A, D = self.A, self.D
        path = [self._node(ctx[:k]) for k in range(D + 1)]
        nd = path[D]
        pred = (nd[0] + 0.5) / (nd[1] + A / 2)
        for k in range(D - 1, -1, -1):
            nd = path[k]
            w = math.exp(LOG_HALF + nd[2] - nd[3])
            pred = w * (nd[0] + 0.5) / (nd[1] + A / 2) + (1 - w) * pred
        return pred

    def update(self, ctx, a):
        A, D = self.A, self.D
        delta = 0.0
        for k in range(D, -1, -1):
            nd = self._node(ctx[:k])
            nd[2] += math.log((nd[0][a] + 0.5) / (nd[1] + A / 2))
            nd[0][a] += 1
            nd[1] += 1
            old = nd[3]
            if k == D:
                nd[3] = nd[2]
            else:
                nd[4] += delta
                nd[3] = np.logaddexp(LOG_HALF + nd[2], LOG_HALF + nd[4])
            delta = nd[3] - old

    def root_weight(self):
        nd = self._node(())
        return math.exp(LOG_HALF + nd[2] - nd[3])


# ----------------------------------------------------------------------------------------
# PPM-C with escape and exclusion
# ----------------------------------------------------------------------------------------
class PPMC:
    def __init__(self, A, order):
        self.A, self.order = A, order
        self.tab = [dict() for _ in range(order + 1)]

    def predict(self, hist):
        A = self.A
        p = np.zeros(A)
        excl = np.zeros(A, dtype=bool)
        mass = 1.0
        for k in range(min(self.order, len(hist)), -1, -1):
            ctx = tuple(hist[len(hist) - k:]) if k else ()
            c = self.tab[k].get(ctx)
            if c is None:
                continue
            c = np.where(excl, 0.0, c)
            n = c.sum()
            if n == 0:
                continue
            d = (c > 0).sum()
            p += mass * c / (n + d)
            mass *= d / (n + d)
            excl |= c > 0
        rem = (~excl).sum()
        if rem:
            p[~excl] += mass / rem
        else:
            p += mass / A
        return p / p.sum()

    def update(self, hist, a):
        for k in range(min(self.order, len(hist)) + 1):
            ctx = tuple(hist[len(hist) - k:]) if k else ()
            c = self.tab[k].get(ctx)
            if c is None:
                c = np.zeros(self.A)
                self.tab[k][ctx] = c
            c[a] += 1


# ----------------------------------------------------------------------------------------
# LZ78 incremental-parsing predictor
# ----------------------------------------------------------------------------------------
class LZ78:
    """Ziv-Lempel incremental parsing tree.  Prediction at the current node: its child
    counts, smoothed towards the order-0 KT estimate with strength beta (fixed, = 4)."""

    def __init__(self, A, beta=4.0):
        self.A, self.beta = A, beta
        self.counts = {(): np.zeros(A)}
        self.cur = ()
        self.c0 = np.zeros(A)

    def predict(self):
        base = (self.c0 + 0.5) / (self.c0.sum() + self.A / 2)
        c = self.counts[self.cur]
        return (c + self.beta * base) / (c.sum() + self.beta)

    def update(self, a):
        self.c0[a] += 1
        self.counts[self.cur][a] += 1
        nxt = self.cur + (a,)
        if nxt in self.counts:
            self.cur = nxt
        else:
            self.counts[nxt] = np.zeros(self.A)
            self.cur = ()


# ----------------------------------------------------------------------------------------
# Pooled, batch-per-night binary CTW (one tree shared by J exchangeable indicator series)
# ----------------------------------------------------------------------------------------
class PooledCTW:
    """Binary target x[t, j]; context ctx[t, j, :D] with symbols in 0..m-1, most relevant
    first.  All J series share one context tree.  Within a night the J predictions use the
    counts frozen at the end of the previous night (conditionally independent given the
    past), so every tree model is a valid prequential model and the weighting is exact."""

    def __init__(self, m, D):
        self.m, self.D = m, D
        self.a = [np.zeros(m ** k) for k in range(D + 1)]
        self.b = [np.zeros(m ** k) for k in range(D + 1)]
        self.lpe = [np.zeros(m ** k) for k in range(D + 1)]
        self.lpw = [np.zeros(m ** k) for k in range(D + 1)]

    def ids(self, ctx):
        """ctx: (J, D) -> list of D+1 arrays of node ids"""
        J = ctx.shape[0]
        out = [np.zeros(J, dtype=np.int64)]
        cur = np.zeros(J, dtype=np.int64)
        for k in range(self.D):
            cur = cur + ctx[:, k] * (self.m ** k)
            out.append(cur.copy())
        return out

    def predict(self, ids):
        D = self.D
        pes = [(self.a[k][ids[k]] + 0.5) / (self.a[k][ids[k]] + self.b[k][ids[k]] + 1.0)
               for k in range(D + 1)]
        pred = pes[D]
        for k in range(D - 1, -1, -1):
            w = np.exp(LOG_HALF + self.lpe[k][ids[k]] - self.lpw[k][ids[k]])
            pred = w * pes[k] + (1 - w) * pred
        return pred, pes

    def update(self, ids, pes, x):
        D, m = self.D, self.m
        for k in range(D + 1):
            ll = np.where(x == 1, np.log(pes[k]), np.log1p(-pes[k]))
            size = m ** k
            self.lpe[k] += np.bincount(ids[k], weights=ll, minlength=size)
            self.a[k] += np.bincount(ids[k], weights=x, minlength=size)
            self.b[k] += np.bincount(ids[k], weights=1 - x, minlength=size)
        self.lpw[D] = self.lpe[D].copy()
        for k in range(D - 1, -1, -1):
            child = self.lpw[k + 1].reshape(m, m ** k).sum(axis=0)
            self.lpw[k] = np.logaddexp(LOG_HALF + self.lpe[k], LOG_HALF + child)

    def root_weight(self):
        return float(np.exp(LOG_HALF + self.lpe[0][0] - self.lpw[0][0]))


def lagged(arr, lag, fill=0):
    """arr[t - lag] aligned at t, for t = 0..n (n+1 rows: the last row is the forecast)."""
    n = arr.shape[0]
    out = np.full((n + 1,) + arr.shape[1:], fill, dtype=arr.dtype)
    if lag <= n:
        out[lag:] = arr[: n + 1 - lag]
    return out


# ----------------------------------------------------------------------------------------
# Ball experts
# ----------------------------------------------------------------------------------------
BALL_EXPERTS = ["kt0", "ppmc3", "lz78", "ctw_parity8", "ctw_quart4", "ctw_jointquart4",
                "ctw_joint16", "ctw_cross16", "pooled_ind8"]


def ball_experts(own, other):
    """own, other: int arrays (n,) with values 0..15.  Returns {name: P (n+1, 16)}; row t is
    the predictive distribution for night t built from nights < t; row n is the forecast."""
    n = len(own)
    A = A_BALL
    P = {k: np.zeros((n + 1, A)) for k in BALL_EXPERTS}
    c0 = np.zeros(A)
    ppm = PPMC(A, 3)
    lz = LZ78(A)
    par = own % 2
    qo = own // 4
    qx = other // 4
    ctw_par = SeqCTW(2, 8)
    ctw_q = SeqCTW(4, 4)
    ctw_jq = SeqCTW(4, 4)
    ctw_j16 = SeqCTW(16, 2)
    ctw_x16 = SeqCTW(16, 2)
    pooled = PooledCTW(2, 8)
    Xind = np.zeros((n, A), dtype=np.int64)
    Xind[np.arange(n), own] = 1
    lag_ind = np.stack([lagged(Xind, l) for l in range(1, 9)], axis=2)  # (n+1, 16, 8)

    def past(seq, t, lag):
        return int(seq[t - lag]) if t - lag >= 0 else 0

    hist = []
    qcls = np.arange(A) // 4
    pcls = np.arange(A) % 2
    for t in range(n + 1):
        kt0 = (c0 + 0.5) / (t + A / 2)
        P["kt0"][t] = kt0
        P["ppmc3"][t] = ppm.predict(hist)
        P["lz78"][t] = lz.predict()
        # reduced targets: class probability from CTW, within-class share from kt0
        ctx_par = tuple(past(par, t, l) for l in range(1, 9))
        pp = ctw_par.predict(ctx_par)
        share = kt0 / np.bincount(pcls, weights=kt0, minlength=2)[pcls]
        P["ctw_parity8"][t] = pp[pcls] * share
        ctx_q = tuple(past(qo, t, l) for l in range(1, 5))
        pq = ctw_q.predict(ctx_q)
        shareq = kt0 / np.bincount(qcls, weights=kt0, minlength=4)[qcls]
        P["ctw_quart4"][t] = pq[qcls] * shareq
        ctx_jq = (past(qo, t, 1), past(qx, t, 1), past(qo, t, 2), past(qx, t, 2))
        pjq = ctw_jq.predict(ctx_jq)
        P["ctw_jointquart4"][t] = pjq[qcls] * shareq
        ctx_j = (past(own, t, 1), past(other, t, 1))
        P["ctw_joint16"][t] = ctw_j16.predict(ctx_j)
        ctx_x = (past(other, t, 1), past(own, t, 1))
        P["ctw_cross16"][t] = ctw_x16.predict(ctx_x)
        ids = pooled.ids(lag_ind[t])
        pr, pes = pooled.predict(ids)
        P["pooled_ind8"][t] = pr / pr.sum()
        if t == n:
            break
        a = int(own[t])
        c0[a] += 1
        ppm.update(hist, a)
        lz.update(a)
        hist.append(a)
        ctw_par.update(ctx_par, int(par[t]))
        ctw_q.update(ctx_q, int(qo[t]))
        ctw_jq.update(ctx_jq, int(qo[t]))
        ctw_j16.update(ctx_j, a)
        ctw_x16.update(ctx_x, a)
        pooled.update(ids, pes, Xind[t].astype(float))
    info = {"root_w": {"ctw_parity8": ctw_par.root_weight(), "ctw_quart4": ctw_q.root_weight(),
                       "ctw_jointquart4": ctw_jq.root_weight(),
                       "ctw_joint16": ctw_j16.root_weight(),
                       "ctw_cross16": ctw_x16.root_weight(),
                       "pooled_ind8": pooled.root_weight()}}
    return P, info


def bayes_mixture(P, y, names):
    """Bayesian mixture (uniform prior, weights = exp(-cumulative log loss)) of the experts.
    P[name]: (n+1, K) predictive distributions; y: (n,) outcomes.  Returns (n+1, K), weights
    (n+1, E)."""
    n = len(y)
    E = len(names)
    ll = np.zeros((n, E))
    for e, k in enumerate(names):
        ll[:, e] = np.log(P[k][np.arange(n), y])
    cum = np.vstack([np.zeros((1, E)), np.cumsum(ll, axis=0)])
    cum -= cum.max(axis=1, keepdims=True)
    w = np.exp(cum)
    w /= w.sum(axis=1, keepdims=True)
    mix = sum(w[:, [e]] * P[k] for e, k in enumerate(names))
    return mix, w


# ----------------------------------------------------------------------------------------
# Main-number experts (43 indicator series, pooled trees)
# ----------------------------------------------------------------------------------------
MAIN_EXPERTS = ["freq", "own8", "cross6", "decade3"]
DECADE = np.minimum(np.arange(1, N_MAIN + 1) // 10, 4)  # 1-9, 10-19, 20-29, 30-39, 40-43


def main_experts(X, Xo):
    """X, Xo: (n, 43) indicators for this machine and the other.  Returns {name: P (n+1, 43)}
    with P[t, j] = predictive probability that number j+1 is drawn on night t."""
    n = X.shape[0]
    J = N_MAIN
    P = {k: np.zeros((n + 1, J)) for k in MAIN_EXPERTS}
    beta = 43.0
    cum = np.vstack([np.zeros((1, J)), np.cumsum(X, axis=0)])
    tt = np.arange(n + 1)[:, None]
    P["freq"] = (cum + beta * 5 / 43) / (tt + beta)
    own_ctx = np.stack([lagged(X, l) for l in range(1, 9)], axis=2)
    cross_ctx = np.stack([lagged(Xo, 1), lagged(X, 1), lagged(Xo, 2), lagged(X, 2),
                          lagged(Xo, 3), lagged(X, 3)], axis=2)
    dec_count = np.stack([X[:, DECADE == d].sum(axis=1) for d in range(5)], axis=1)  # (n,5)
    dec_of_j = np.minimum(dec_count[:, DECADE], 3)  # (n, 43)
    dec_ctx = np.stack([lagged(dec_of_j, l) for l in range(1, 4)], axis=2)
    trees = {"own8": (PooledCTW(2, 8), own_ctx), "cross6": (PooledCTW(2, 6), cross_ctx),
             "decade3": (PooledCTW(4, 3), dec_ctx)}
    for t in range(n + 1):
        for k, (tree, ctx) in trees.items():
            ids = tree.ids(ctx[t])
            pr, pes = tree.predict(ids)
            P[k][t] = pr
            if t < n:
                tree.update(ids, pes, X[t].astype(float))
    info = {"root_w": {k: trees[k][0].root_weight() for k in trees}}
    return P, info


def main_mixture(P, X, names):
    n = X.shape[0]
    E = len(names)
    ll = np.zeros((n, E))
    for e, k in enumerate(names):
        p = np.clip(P[k][:n], 1e-12, 1 - 1e-12)
        ll[:, e] = (X * np.log(p) + (1 - X) * np.log1p(-p)).sum(axis=1)
    cum = np.vstack([np.zeros((1, E)), np.cumsum(ll, axis=0)])
    cum -= cum.max(axis=1, keepdims=True)
    w = np.exp(cum)
    w /= w.sum(axis=1, keepdims=True)
    mix = sum(w[:, [e]] * P[k] for e, k in enumerate(names))
    return mix, w


def ranking(p):
    """Full ranking (1-based labels), most likely first; ties broken by label, ascending."""
    order = np.lexsort((np.arange(len(p)), -np.round(p, 15)))
    return [int(i) + 1 for i in order]
