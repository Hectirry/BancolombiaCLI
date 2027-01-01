"""
Is the history more even than a fair machine makes it, and can "cold" numbers be played on it?

Seen on 2026-12-25 while testing the scorer of the blind challenge: the five most drawn numbers of
each machine did badly on the last 150 nights and the five least drawn did well. A history that ends
up too even is the same fact seen from the other side: whoever was behind had to catch up. This
script measures both, on the real draws and on fair histories of the same length, so that each real
figure comes with the share of fair machines that show as much.

Statistics (mains: 43 numbers, five a draw; balls: 16, one a draw; each machine and both pooled):
  chi2      Pearson statistic of the final counts (low = too even)
  blocks    sum of the Pearson statistics of consecutive blocks of 50 draws (local evenness)
  coldrank  walk-forward from draw 101: mean rank of what was drawn when everything is ordered from
            least to most drawn so far (ties to the lower number); below the fair mean = cold wins
  cold5     walk-forward from draw 101: matches a draw of the five least drawn so far (mains only)
  hot5      the same for the five most drawn
  repeat    numbers shared by consecutive draws of the same machine, lags 1..3 (mains only)
  chi2@n    the Pearson statistic after the first n draws (when did the evenness appear?)
  ticket_*  the ticket's view: counts pooled over both machines, the five least (most) drawn scored
            on both draws of the night
  corr      correlation between the two machines' final counts (a physical cause common to the two
            ball sets, such as the ink of the digits, would make it positive)

  python -I dispersion.py <all.json> <out.json> [histories=4000] [seed=1]
"""
import json, sys
import numpy as np

path, out = sys.argv[1], sys.argv[2]
H = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
real = json.load(open(path))
N = len(real["baloto"])
START, BLOCK = 100, 50
CHECKPOINTS = (100, 200, 300, 400, 500, 600, 700, 800, 900)


def onehot_mains(draws):           # (N, 43) 0/1
    m = np.zeros((len(draws), 43), dtype=np.int16)
    for i, d in enumerate(draws):
        m[i, np.array(d["main"]) - 1] = 1
    return m


def onehot_balls(draws):           # (N, 16) 0/1
    m = np.zeros((len(draws), 16), dtype=np.int16)
    for i, d in enumerate(draws):
        m[i, d["super"] - 1] = 1
    return m


def stats(x, pick):
    """x: (H, N, K) 0/1 indicators, `pick` items a draw. Returns a dict of (H,) arrays."""
    Hh, n, K = x.shape
    counts = x.sum(axis=1).astype(float)
    e = n * pick / K
    res = {"chi2": ((counts - e) ** 2 / e).sum(axis=1)}
    for upto in CHECKPOINTS:
        if upto < n:
            c = x[:, :upto].sum(axis=1).astype(float)
            res[f"chi2@{upto}"] = ((c - upto * pick / K) ** 2 / (upto * pick / K)).sum(axis=1)
    nb = n // BLOCK
    blocks = x[:, :nb * BLOCK].reshape(Hh, nb, BLOCK, K).sum(axis=2).astype(float)
    eb = BLOCK * pick / K
    res["blocks"] = ((blocks - eb) ** 2 / eb).sum(axis=(1, 2))
    # walk-forward ranks, least drawn first
    cum = np.zeros((Hh, K), dtype=np.int32)
    coldrank = np.zeros(Hh)
    cold5 = np.zeros(Hh)
    hot5 = np.zeros(Hh)
    for t in range(n):
        if t >= START:
            order = np.argsort(cum, axis=1, kind="stable")              # least drawn first, ties to the lower number
            rank = np.empty_like(order)
            np.put_along_axis(rank, order, np.arange(1, K + 1)[None, :].repeat(Hh, 0), axis=1)
            drawn = x[:, t, :].astype(bool)
            coldrank += (rank * drawn).sum(axis=1) / pick
            if pick == 5:
                cold5 += np.take_along_axis(x[:, t, :], order[:, :5], axis=1).sum(axis=1)
                hot_order = np.argsort(-cum, axis=1, kind="stable")     # most drawn first, ties to the lower number
                hot5 += np.take_along_axis(x[:, t, :], hot_order[:, :5], axis=1).sum(axis=1)
        cum += x[:, t, :]
    res["coldrank"] = coldrank / (n - START)
    if pick == 5:
        res["cold5"] = cold5 / (n - START)
        res["hot5"] = hot5 / (n - START)
        for lag in (1, 2, 3):
            res[f"repeat{lag}"] = (x[:, lag:, :] * x[:, :-lag, :]).sum(axis=(1, 2)) / (n - lag)
    return res


def ticket_view(xb, xr):
    """Mains only. Counts pooled over both machines; the five least (and most) drawn play both draws."""
    Hh, n, K = xb.shape
    cum = np.zeros((Hh, K), dtype=np.int32)
    cold = np.zeros(Hh); hot = np.zeros(Hh)
    for t in range(n):
        if t >= START:
            both = xb[:, t, :] + xr[:, t, :]
            cold += np.take_along_axis(both, np.argsort(cum, axis=1, kind="stable")[:, :5], axis=1).sum(axis=1)
            hot += np.take_along_axis(both, np.argsort(-cum, axis=1, kind="stable")[:, :5], axis=1).sum(axis=1)
        cum += xb[:, t, :] + xr[:, t, :]
    draws = 2 * (n - START)
    return {"ticket_cold5": cold / draws, "ticket_hot5": hot / draws}


CHUNK = 1000


def fair(rng, K, pick, size):
    keys = rng.random((size, N, K), dtype=np.float32)
    idx = np.argpartition(keys, pick - 1, axis=2)[:, :, :pick]
    x = np.zeros((size, N, K), dtype=np.int16)
    np.put_along_axis(x, idx, 1, axis=2)
    return x


def fair_stats(rng, K, pick):
    """Statistics of H fair pairs of machines, simulated CHUNK at a time."""
    parts_b, parts_r, parts_t, parts_c = [], [], [], []
    for begin in range(0, H, CHUNK):
        size = min(CHUNK, H - begin)
        xb, xr = fair(rng, K, pick, size), fair(rng, K, pick, size)
        parts_b.append(stats(xb, pick)); parts_r.append(stats(xr, pick))
        if pick == 5:
            parts_t.append(ticket_view(xb, xr))
        cb, cr = xb.sum(axis=1).astype(float), xr.sum(axis=1).astype(float)
        cb -= cb.mean(axis=1, keepdims=True); cr -= cr.mean(axis=1, keepdims=True)
        parts_c.append((cb * cr).sum(axis=1) / np.sqrt((cb ** 2).sum(axis=1) * (cr ** 2).sum(axis=1)))
    join = lambda parts: {k: np.concatenate([p[k] for p in parts]) for k in parts[0]} if parts else {}
    return join(parts_b), join(parts_r), join(parts_t), np.concatenate(parts_c)


rng = np.random.default_rng(seed)
report = {"nights": N, "histories": H, "start": START, "block": BLOCK}
for kind, K, pick, hot in (("mains", 43, 5, onehot_mains), ("balls", 16, 1, onehot_balls)):
    xb, xr = hot(real["baloto"])[None], hot(real["revancha"])[None]
    rb, rr = stats(xb, pick), stats(xr, pick)
    fb, fr, tv_fair, fc = fair_stats(rng, K, pick)
    section = {}
    if pick == 5:
        tv_real = ticket_view(xb, xr)
        for key in tv_real:
            r, f = tv_real[key][0], tv_fair[key]
            section[key] = {"pooled": {"real": float(r), "fair_mean": float(f.mean()), "fair_sd": float(f.std()),
                                       "z": float((r - f.mean()) / f.std()),
                                       "share_fair_at_or_below": float((f <= r).mean()),
                                       "share_fair_at_or_above": float((f >= r).mean())}}
    for key in rb:
        row = {}
        for name, r, f in (("baloto", rb[key][0], fb[key]), ("revancha", rr[key][0], fr[key]),
                           ("pooled", (rb[key][0] + rr[key][0]) / 2, (fb[key] + fr[key]) / 2)):
            row[name] = {"real": float(r), "fair_mean": float(f.mean()), "fair_sd": float(f.std()),
                         "z": float((r - f.mean()) / f.std()),
                         "share_fair_at_or_below": float((f <= r).mean()), "share_fair_at_or_above": float((f >= r).mean())}
        section[key] = row
    # correlation of the two machines' final counts
    cb, cr = xb[0].sum(axis=0), xr[0].sum(axis=0)
    corr = float(np.corrcoef(cb, cr)[0, 1])
    section["corr"] = {"real": corr, "fair_sd": float(fc.std()), "share_fair_abs_at_or_above": float((np.abs(fc) >= abs(corr)).mean())}
    report[kind] = section
    print(f"\n{kind.upper()} — {N} nights a machine, {H} fair histories")
    for key, row in section.items():
        if key == "corr":
            print(f"  corr between machines' counts: {row['real']:+.3f} (fair sd {row['fair_sd']:.3f}; |corr| this large in {row['share_fair_abs_at_or_above']:.1%} of fair pairs)")
            continue
        for name in ("baloto", "revancha", "pooled"):
            if name not in row:
                continue
            v = row[name]
            print(f"  {key:9s} {name:9s} real {v['real']:9.4f}  fair {v['fair_mean']:9.4f} ± {v['fair_sd']:.4f}  z {v['z']:+.2f}  "
                  f"fair ≤ real {v['share_fair_at_or_below']:.1%}, ≥ real {v['share_fair_at_or_above']:.1%}")
json.dump(report, open(out, "w"), indent=1)
