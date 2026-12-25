"""Researcher M - empirical-Bayes conditional-frequency model of a physical cause.

For the next night, every condition a physical cause would act through (the
weekday, the month, the days since the previous draw, the draw index modulo k,
the ball/numbers of the previous night on either machine, the trailing era) is
turned into a relative deviation of each ball/number from its pooled rate, and
shrunk by a normal-normal empirical-Bayes factor B = tau^2 / (tau^2 + sigma^2):
tau^2 is the method-of-moments excess of the condition's chi-square over what a
fair machine gives, so a condition whose table is no more dispersed than chance
gets weight exactly zero. No free parameter is tuned.
"""
import datetime
import numpy as np

MACHINES = ('baloto', 'revancha')
MODK = tuple(range(2, 13))
ERA = 100


def parse(hist):
    dates = [datetime.date.fromisoformat(r['date']) for r in hist['baloto']]
    out = {}
    for m in MACHINES:
        rows = hist[m]
        ball = np.array([r['super'] for r in rows], dtype=int) - 1
        X = np.zeros((len(rows), 43))
        for i, r in enumerate(rows):
            X[i, np.array(r['main'], dtype=int) - 1] = 1.0
        Bm = np.zeros((len(rows), 16))
        Bm[np.arange(len(rows)), ball] = 1.0
        out[m] = (ball, Bm, X)
    return dates, out


def next_date(dates):
    """Next draw date from the schedule seen in the last nine nights."""
    recent = {x.weekday() for x in dates[-9:]}
    sched = {0, 2, 5} if 0 in recent else {2, 5}
    x = dates[-1] + datetime.timedelta(days=1)
    while x.weekday() not in sched:
        x += datetime.timedelta(days=1)
    return x


def calendar_labels(dates):
    """Labels of the history nights and of the night to predict (last element)."""
    alld = list(dates) + [next_date(dates)]
    wd = np.array([{0: 0, 2: 1, 5: 2}.get(x.weekday(), 1) for x in alld])
    mo = np.array([x.month - 1 for x in alld])
    gap = np.array([2] + [min(max((alld[i] - alld[i - 1]).days, 2), 4) - 2 for i in range(1, len(alld))])
    return dict(weekday=(wd, 3), month=(mo, 12), gap=(gap, 3))


def eb_condition(lab, L, active, Y, unit, S):
    """Posterior-mean relative deviation of each column of Y at level `active`.
    lab: level of each history night; unit: fair expectation of the chi-square
    per free level (15 for the ball, 38 for the mains); S: balls per draw."""
    n, J = Y.shape
    G = np.zeros((n, L))
    G[np.arange(n), lab] = 1.0
    ng = G.sum(0)
    used = ng > 0
    q = (Y.sum(0) + 1.0) / (n + J / S)
    O = G.T @ Y
    E = np.outer(ng, q)
    chi2 = (((O - E) ** 2)[used] / E[used]).sum()
    Lu = int(used.sum())
    if Lu < 2 or ng[active] == 0:
        return np.zeros(J), 0.0
    df = (Lu - 1) * unit
    tau2 = max(0.0, (chi2 - df) / (n * S * (Lu - 1) / Lu))
    if tau2 == 0.0:
        return np.zeros(J), 0.0
    dev = O[active] / (ng[active] * q) - 1.0
    sig2 = (1.0 - q) / (ng[active] * q)
    Bf = tau2 / (tau2 + sig2)
    return Bf * dev, float(Bf.mean())


def eb_main(Y, S):
    n, J = Y.shape
    q0 = S / J
    c = Y.sum(0)
    chi2 = ((c - n * q0) ** 2 / (n * q0)).sum()
    unit = J * (1 - q0)
    tau2 = max(0.0, (chi2 - unit) / (n * S))
    dev = c / (n * q0) - 1.0
    if tau2 == 0.0:
        return np.zeros(J), dev, 0.0
    Bf = tau2 / (tau2 + (1 - q0) / (n * q0))
    return Bf * dev, dev, Bf


def eb_repeat(Xprev, Xnow, last):
    """Pooled repeat/avoid effect of the previous draw's numbers (one signed parameter)."""
    ov = (Xprev * Xnow).sum(1)
    n = len(ov)
    d = ov.mean() / (25 / 43) - 1.0
    sig2 = 0.46485 / n / (25 / 43) ** 2
    tau2 = max(0.0, d * d - sig2)
    Bf = tau2 / (tau2 + sig2)
    return Bf * d * np.where(last > 0, 1.0, -5.0 / 38.0), Bf


def contributions(dates, data, m):
    """dict group -> (ball contribution[16], mains contribution[43]) for the next night on machine m."""
    other = MACHINES[1 - MACHINES.index(m)]
    ball, Bm, X = data[m]
    oball, oBm, oX = data[other]
    n = len(ball)
    out = {}
    # pooled frequency
    cb, devb, _ = eb_main(Bm, 1)
    cm, devm, _ = eb_main(X, 5)
    out['main'] = (cb, cm)
    out['hot'] = (devb, devm)
    # schedule
    sb, sm = np.zeros(16), np.zeros(43)
    cal = calendar_labels(dates)
    for name, (lab, L) in cal.items():
        sb += eb_condition(lab[:-1], L, lab[-1], Bm, 15, 1)[0]
        sm += eb_condition(lab[:-1], L, lab[-1], X, 38, 5)[0]
    cb_cal, cm_cal = sb.copy(), sm.copy()
    rb, rm = np.zeros(16), np.zeros(43)
    idx = np.arange(n)
    for k in MODK:
        rb += eb_condition(idx % k, k, n % k, Bm, 15, 1)[0]
        rm += eb_condition(idx % k, k, n % k, X, 38, 5)[0]
    out['cal'] = (cb_cal, cm_cal)
    out['rot'] = (rb, rm)
    # lags: previous night's ball on either machine -> ball; previous night's numbers -> numbers
    lb = eb_condition(ball[:-1], 16, ball[-1], Bm[1:], 15, 1)[0]
    lb += eb_condition(oball[:-1], 16, oball[-1], Bm[1:], 15, 1)[0]
    lm = eb_repeat(X[:-1], X[1:], X[-1])[0] + eb_repeat(oX[:-1], X[1:], oX[-1])[0]
    out['lag'] = (lb, lm)
    # drift: trailing era against the rest
    lab = (n - 1 - idx) // ERA
    L = int(lab.max()) + 1
    if (lab == L - 1).sum() < ERA // 2 and L > 2:
        lab = np.minimum(lab, L - 2)
        L -= 1
    out['drift'] = (eb_condition(lab, L, 0, Bm, 15, 1)[0], eb_condition(lab, L, 0, X, 38, 5)[0])
    return out


CONFIGS = {
    'hot': ('hot',),
    'cold': ('-hot',),
    'eb_full': ('main', 'cal', 'rot', 'lag', 'drift'),
    'eb_cal': ('cal',),
    'eb_rot': ('rot',),
    'eb_lag': ('lag',),
    'eb_drift': ('drift',),
}


def ranking(score, tiebreak):
    """Full ranking 1-based, best first; ties broken by `tiebreak` (higher first), then by number."""
    order = np.lexsort((np.arange(len(score)), -tiebreak, -np.round(score, 12)))
    return [int(i) + 1 for i in order]


def score_config(contrib, cfg):
    sb, sm = np.zeros(16), np.zeros(43)
    for g in CONFIGS[cfg]:
        sign = -1.0 if g.startswith('-') else 1.0
        b, mm = contrib[g.lstrip('-')]
        sb += sign * b
        sm += sign * mm
    return sb, sm


def predict(hist, cfg='eb_full'):
    dates, data = parse(hist)
    res = {}
    for m in MACHINES:
        c = contributions(dates, data, m)
        sb, sm = score_config(c, cfg)
        res[m] = dict(balls=ranking(sb, c['hot'][0]), mains=ranking(sm, c['hot'][1]))
    return res
