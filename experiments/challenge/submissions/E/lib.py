"""Researcher E — feature bank, rule bank and vectorised walk-forward evaluation.

Every feature of row t is computed from nights < t only (0-indexed draws 0..t-1).
Row T (one past the last night) is the prediction row.
"""
import json
import datetime
import numpy as np

KB, KM = 16, 43
WINDOWS = [1, 2, 3, 5, 10, 20, 50, 100, 200]
HALF = [2, 5, 15, 50, 150]
GMAX = {16: 120, 43: 60}
ALPHA = 5.0
N_DERIVED = 120
DERIVED_SEED = 20261225
MACHINES = ("baloto", "revancha")


def load(path):
    d = json.load(open(path))
    out = {}
    for m in MACHINES:
        out[m] = dict(
            balls=np.array([x["super"] for x in d[m]], dtype=np.int64) - 1,
            mains=np.array([x["main"] for x in d[m]], dtype=np.int64).reshape(-1, 5) - 1,
        )
    dates = [datetime.date.fromisoformat(x["date"]) for x in d["baloto"]]
    return out, dates


def calendar(dates):
    """Weekday/month of every past night, and the INFERRED weekday/month of night t from dates < t."""
    T = len(dates)
    wd_hist = np.array([x.weekday() for x in dates], dtype=np.int64)
    mo_hist = np.array([x.month - 1 for x in dates], dtype=np.int64)
    wd_next = np.zeros(T + 1, dtype=np.int64)
    mo_next = np.zeros(T + 1, dtype=np.int64)
    for t in range(T + 1):
        if t == 0:
            d = dates[0] if T else datetime.date(2018, 1, 3)
        else:
            allowed = {x.weekday() for x in dates[max(0, t - 9):t]}
            d = dates[t - 1] + datetime.timedelta(days=1)
            while d.weekday() not in allowed:
                d += datetime.timedelta(days=1)
        wd_next[t] = d.weekday()
        mo_next[t] = d.month - 1
    return wd_hist, mo_hist, wd_next, mo_next


def indicator(arr, K):
    T = arr.shape[0]
    X = np.zeros((T, K), dtype=np.float64)
    if arr.ndim == 1:
        X[np.arange(T), arr] = 1.0
    else:
        X[np.arange(T)[:, None], arr] = 1.0
    return X


def _features(X, Y, cal, balls=None):
    """Features of one target on one machine. X = own indicator [T,K], Y = other machine's.
    balls: own ball sequence when K == 16 (for the pair-context successor)."""
    T, K = X.shape
    m = 1 if K == KB else 5
    p = m / K
    Gm = GMAX[K]
    tt = np.arange(T + 1)
    F = {}

    def prefix(A):
        C = np.zeros((T + 1,) + A.shape[1:])
        C[1:] = np.cumsum(A, axis=0)
        return C

    C = prefix(X)
    CY = prefix(Y)
    fall = C / np.maximum(tt, 1)[:, None]
    fallY = CY / np.maximum(tt, 1)[:, None]
    for w in WINDOWS:
        F[f"f{w}"] = C - C[np.maximum(tt - w, 0)]
    F["fall"] = fall

    def absence(Xa):
        idx = np.where(Xa > 0, np.arange(T)[:, None], -1)
        last = np.full((T + 1, K), -1, dtype=np.int64)
        if T:
            last[1:] = np.maximum.accumulate(idx, axis=0)
        return tt[:, None] - last, last

    absn, last = absence(X)
    absY, _ = absence(Y)
    F["abs"] = absn.astype(np.float64)
    F["labs"] = np.log(absn)

    # exponential averages
    decay = np.array([0.5 ** (1.0 / h) for h in HALF])
    E = np.full((T + 1, len(HALF), K), p)
    EY = np.full((T + 1, len(HALF), K), p)
    for t in range(T):
        E[t + 1] = decay[:, None] * E[t] + (1 - decay)[:, None] * X[t][None, :]
        EY[t + 1] = decay[:, None] * EY[t] + (1 - decay)[:, None] * Y[t][None, :]
    for k, h in enumerate(HALF):
        F[f"ema{h}"] = E[:, k]

    # stateful: hazards, successors, cross-machine tables
    haz_p = np.zeros((T + 1, K)); haz_i = np.zeros((T + 1, K))
    s1 = np.zeros((T + 1, K)); s2 = np.zeros((T + 1, K))
    so2 = np.zeros((T + 1, K)); co = np.zeros((T + 1, K))
    cx1 = np.zeros((T + 1, K)); sync = np.zeros((T + 1, K)); same_last = np.zeros((T + 1, K))
    hp = np.zeros(Gm + 1); hi = np.zeros((K, Gm + 1))
    N1 = np.zeros((K, K)); N2 = np.zeros((K, K)); P = np.zeros((K, K))
    NX = np.zeros((K, K)); Q = np.zeros((K, K))
    N2ctx = np.zeros((K * K, K)) if balls is not None else None
    ar = np.arange(K)
    for t in range(T + 1):
        g = np.minimum(absn[t], Gm)
        hp_ge = hp[::-1].cumsum()[::-1]
        haz_p[t] = (hp[g] + ALPHA * p) / (hp_ge[g] + ALPHA)
        hi_ge = hi[:, ::-1].cumsum(axis=1)[:, ::-1]
        haz_i[t] = (hi[ar, g] + ALPHA * p) / (hi_ge[ar, g] + ALPHA)
        ft = fall[t]
        if t >= 1:
            x1 = X[t - 1]; y1 = Y[t - 1]
            s1[t] = x1 @ N1 - (x1 @ N1.sum(axis=1)) / m * ft
            cx1[t] = y1 @ NX - (y1 @ NX.sum(axis=1)) / m * ft
            same_last[t] = y1 @ Q - (y1 @ Q.sum(axis=1)) / m * ft
            if m > 1:
                co[t] = x1 @ P - (x1 @ P.sum(axis=1)) / (m - 1) * ft
            sync[t] = np.diagonal(Q) - C[t] * CY[t] / t
        if t >= 2:
            x2 = X[t - 2]
            s2[t] = x2 @ N2 - (x2 @ N2.sum(axis=1)) / m * ft
            if balls is not None:
                so2[t] = N2ctx[balls[t - 2] * K + balls[t - 1]]
        if t < T:
            x = X[t]
            drawn = np.nonzero(x)[0]
            for i in drawn:
                if last[t, i] >= 0:
                    gap = min(int(absn[t, i]), Gm)
                    hp[gap] += 1; hi[i, gap] += 1
            if t >= 1:
                N1 += np.outer(X[t - 1], x); NX += np.outer(Y[t - 1], x)
            if t >= 2:
                N2 += np.outer(X[t - 2], x)
                if balls is not None:
                    N2ctx[balls[t - 2] * K + balls[t - 1], balls[t]] += 1
            if m > 1:
                P += np.outer(x, x) - np.diag(x)
            Q += np.outer(Y[t], x)
    F["haz_pool"] = haz_p; F["haz_item"] = haz_i
    F["succ1"] = s1; F["succ2"] = s2
    if balls is not None:
        F["succ_pair"] = so2
    else:
        F["cooc_last"] = co

    # calendar-conditional frequencies (lift over the all-time rate), inferred next weekday/month
    wd_hist, mo_hist, wd_next, mo_next = cal
    for name, hist, nxt, n in (("cal_wd", wd_hist, wd_next, 7), ("cal_mo", mo_hist, mo_next, 12)):
        out = np.zeros((T + 1, K))
        for v in range(n):
            rows = nxt == v
            if not rows.any():
                continue
            sel = (hist == v).astype(np.float64)
            Cv = prefix(X * sel[:, None]); nv = prefix(sel)
            out[rows] = Cv[rows] - nv[rows, None] * fall[rows]
        F[name] = out

    # other machine, same item type
    F["o_f1"] = CY - CY[np.maximum(tt - 1, 0)]
    for w in (5, 20, 100):
        F[f"o_f{w}"] = CY - CY[np.maximum(tt - w, 0)]
    F["o_fall"] = fallY
    F["o_labs"] = np.log(absY)
    F["o_ema5"] = EY[:, HALF.index(5)]
    F["o_ema50"] = EY[:, HALF.index(50)]
    F["x_succ1"] = cx1; F["x_sync"] = sync; F["x_same_last"] = same_last
    return F


def _structural(K, own, other):
    """Identity / layout features. own, other: dicts with balls [T] and mains [T,5]."""
    T = own["balls"].shape[0]
    num = np.arange(K, dtype=np.float64)
    F = {}
    F["num"] = np.tile(num, (T + 1, 1))
    F["parity"] = np.tile((num % 2), (T + 1, 1))
    z = lambda: np.zeros((T + 1, K))
    if K == KB:
        dl = z(); cyc = z(); inm = z(); ino = z()
        lb = own["balls"]
        d = np.abs(num[None, :] - lb[:, None])
        dl[1:] = d; cyc[1:] = np.minimum(d, K - d)
        for src, dst in ((own["mains"], inm), (other["mains"], ino)):
            ind = indicator(src, KM)[:, :K]
            dst[1:] = ind
        F["dist_last"] = dl; F["cyc_last"] = cyc
        F["in_last_mains"] = inm; F["in_olast_mains"] = ino
    else:
        X = indicator(own["mains"], K)
        mind = z(); nb = z(); dig = z(); dec = z(); eqs = z(); eqo = z()
        d = np.abs(num[None, None, :] - own["mains"][:, :, None]).min(axis=1)
        mind[1:] = d
        nbr = np.zeros_like(X); nbr[:, 1:] += X[:, :-1]; nbr[:, :-1] += X[:, 1:]
        nb[1:] = nbr
        n1 = np.arange(1, K + 1)
        same_digit = (n1[:, None] % 10 == n1[None, :] % 10).astype(np.float64)
        same_dec = (n1[:, None] // 10 == n1[None, :] // 10).astype(np.float64)
        dig[1:] = X @ same_digit - X
        dec[1:] = X @ same_dec - X
        eqs[1:] = indicator(own["balls"], K)
        eqo[1:] = indicator(other["balls"], K)
        F["min_dist_last"] = mind; F["neighbour_last"] = nb
        F["same_digit_last"] = dig; F["same_decade_last"] = dec
        F["eq_last_super"] = eqs; F["eq_olast_super"] = eqo
    return F


def standardise(A):
    """z-score across items (axis 1) for every night and column. A: [T,K,nf]."""
    mu = A.mean(axis=1, keepdims=True)
    sd = A.std(axis=1, keepdims=True)
    sd = np.where(sd < 1e-12, 1.0, sd)
    return (A - mu) / sd


def derived_spec(nraw, n=N_DERIVED, seed=DERIVED_SEED):
    rng = np.random.default_rng(seed + nraw)
    ops = ["prod", "max", "min", "abs", "sq", "gate", "thr"]
    spec = []
    for _ in range(n):
        op = ops[rng.integers(len(ops))]
        a, b = rng.choice(nraw, size=2, replace=False)
        th = float(rng.choice([-1.0, 0.0, 1.0]))
        spec.append((op, int(a), int(b), th))
    return spec


def apply_derived(Z, spec):
    cols = []
    for op, a, b, th in spec:
        A = Z[:, :, a]; B = Z[:, :, b]
        if op == "prod": c = A * B
        elif op == "max": c = np.maximum(A, B)
        elif op == "min": c = np.minimum(A, B)
        elif op == "abs": c = np.abs(A)
        elif op == "sq": c = A * A
        elif op == "gate": c = A * (B > 0)
        else: c = (A > th).astype(np.float64)
        cols.append(c)
    return standardise(np.stack(cols, axis=2))


def build_bank(data, cal, rows=None):
    """Returns {machine: {"balls": Z [T+1 or len(rows),16,ncol], "mains": Z [...,43,ncol]}}, names."""
    out = {}; names = {}
    for mi, mch in enumerate(MACHINES):
        own = data[mch]; other = data[MACHINES[1 - mi]]
        out[mch] = {}
        for target, K in (("balls", KB), ("mains", KM)):
            X = indicator(own[target], K); Y = indicator(other[target], K)
            F = _features(X, Y, cal, balls=own["balls"] if K == KB else None)
            F.update(_structural(K, own, other))
            nm = list(F.keys())
            A = np.stack([F[k] for k in nm], axis=2)
            if rows is not None:
                A = A[rows]
            Z = standardise(A)
            spec = derived_spec(len(nm))
            D = apply_derived(Z, spec)
            out[mch][target] = np.concatenate([Z, D], axis=2).astype(np.float32)
            names[target] = nm + [f"d{j}:{s[0]}({nm[s[1]]},{nm[s[2]]},{s[3]})" for j, s in enumerate(spec)]
    return out, names


def make_rules(nraw, ncol, n_random=10000, seed=1):
    """Stage 0 (every column, both signs) + Stage A (random sparse linear, unit norm). W: [ncol, R]."""
    rng = np.random.default_rng(seed + 1000 * ncol)
    W0 = np.concatenate([np.eye(ncol), -np.eye(ncol)], axis=1)
    WA = np.zeros((ncol, n_random))
    for r in range(n_random):
        k = rng.integers(2, 7)
        cols = set()
        while len(cols) < k:
            if rng.random() < 0.6:
                cols.add(int(rng.integers(nraw)))
            else:
                cols.add(int(rng.integers(nraw, ncol)))
        cols = sorted(cols)
        w = rng.normal(size=k)
        WA[cols, r] = w / np.linalg.norm(w)
    return np.concatenate([W0, WA], axis=1).astype(np.float32)


def jitter(T, K, seed=7):
    return (np.random.default_rng(seed + K).random((T, K)) * 1e-4).astype(np.float32)


def evaluate(Z, W, drawn, jit, chunk=1000):
    """Z [Tev,K,ncol] float32, W [ncol,R]; drawn [Tev] or [Tev,5]; jit [Tev,K].
    Returns ranksum [Tev,R] (sum of ranks of the drawn items, 1 = top) and tophits [Tev,R]
    (ball in top 2, or number of drawn mains in the top 5)."""
    Tev, K, ncol = Z.shape
    R = W.shape[1]
    Z2 = np.ascontiguousarray(Z.reshape(Tev * K, ncol))
    ranksum = np.zeros((Tev, R), dtype=np.int16)
    tophits = np.zeros((Tev, R), dtype=np.int8)
    ar = np.arange(Tev)
    d2 = drawn.reshape(Tev, -1)
    topk = 2 if d2.shape[1] == 1 else 5
    for c0 in range(0, R, chunk):
        Wc = W[:, c0:c0 + chunk]
        S = (Z2 @ Wc).reshape(Tev, K, -1) + jit[:, :, None]
        for k in range(d2.shape[1]):
            sd = S[ar, d2[:, k]]
            r = 1 + (S > sd[:, None, :]).sum(axis=1)
            ranksum[:, c0:c0 + chunk] += r.astype(np.int16)
            tophits[:, c0:c0 + chunk] += (r <= topk).astype(np.int8)
    return ranksum, tophits


CH_RANK = {"balls": 8.5, "mains": 22.0}                 # chance mean rank per drawn item
SD_RANK = {"balls": np.sqrt((16 ** 2 - 1) / 12.0),       # sd of one night's mean rank
           "mains": np.sqrt((43 ** 2 - 1) / 12.0 / 5 * (43 - 5) / (43 - 1))}
CH_TOP = {"balls": 2 / 16, "mains": 25 / 43}
SD_TOP = {"balls": np.sqrt(2 / 16 * 14 / 16),
          "mains": np.sqrt(5 * (5 / 43) * (38 / 43) * (38 / 42))}
NDRAWN = {"balls": 1, "mains": 5}


def skill(ranksum, target):
    """chance mean rank − mean rank, per rule (positive = better than chance)."""
    return CH_RANK[target] - ranksum.mean(axis=0) / NDRAWN[target]


def z_skill(s, n, target):
    return s / (SD_RANK[target] / np.sqrt(n))


def spearman(a, b):
    from scipy.stats import rankdata
    ra = rankdata(a); rb = rankdata(b)
    ra -= ra.mean(); rb -= rb.mean()
    den = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
    return float((ra * rb).sum() / den) if den > 0 else 0.0


def es_search(Zd, drawn_d, jit_d, W_init, target, gens=25, mu=50, lam=200, seed=3):
    """(mu+lam) evolutionary strategy on discovery skill only. Returns final population (best first),
    its discovery skill and the number of rules evaluated."""
    rng = np.random.default_rng(seed)
    ncol = W_init.shape[0]
    pop = W_init.copy()
    fit = skill(evaluate(Zd, pop, drawn_d, jit_d)[0], target)
    n_eval = 0
    hist = []
    for g in range(gens):
        pa = pop[:, rng.integers(pop.shape[1], size=lam)]
        pb = pop[:, rng.integers(pop.shape[1], size=lam)]
        mask = rng.random((ncol, lam)) < 0.5
        ch = np.where(mask, pa, pb)
        add = (rng.random((ncol, lam)) < 0.02) * rng.normal(scale=0.5, size=(ncol, lam))
        ch = ch + add
        drop = (rng.random((ncol, lam)) < 0.1)
        ch = np.where(drop, 0.0, ch)
        nrm = np.linalg.norm(ch, axis=0)
        bad = nrm < 1e-9
        ch[:, bad] = pa[:, bad]; nrm[bad] = np.linalg.norm(pa[:, bad], axis=0)
        ch = (ch / nrm).astype(np.float32)
        fc = skill(evaluate(Zd, ch, drawn_d, jit_d)[0], target)
        n_eval += lam
        allW = np.concatenate([pop, ch], axis=1); allF = np.concatenate([fit, fc])
        order = np.argsort(-allF)[:mu]
        pop = allW[:, order]; fit = allF[order]
        hist.append(float(fit[0]))
    return pop, fit, n_eval, hist
