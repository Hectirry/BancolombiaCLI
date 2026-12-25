"""Walk-forward replay of the candidate predictors on the design nights.
The pick for night t uses nights < t only (model.contributions gets the slice)."""
import json, sys
import numpy as np
import model

DESIGN = '/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json'
d = json.load(open(DESIGN))
T = len(d['baloto'])
dates, data = model.parse(d)
START = 400
rows = {}  # (cfg, machine) -> list of (top2, rank, top5, meanrank)
for t in range(START, T):
    sl = {m: tuple(a[:t] for a in data[m]) for m in model.MACHINES}
    for m in model.MACHINES:
        c = model.contributions(dates[:t], sl, m)
        ball = data[m][0][t] + 1
        mains = set(int(i) + 1 for i in np.flatnonzero(data[m][2][t]))
        for cfg in model.CONFIGS:
            sb, sm = model.score_config(c, cfg)
            rb = model.ranking(sb, c['hot'][0])
            rm = model.ranking(sm, c['hot'][1])
            rank_b = rb.index(ball) + 1
            ranks_m = [rm.index(x) + 1 for x in mains]
            rows.setdefault((cfg, m), []).append((int(rank_b <= 2), rank_b, len(mains & set(rm[:5])), float(np.mean(ranks_m))))
    if t % 100 == 0:
        print('night', t + 1, file=sys.stderr)
        sys.stderr.flush()

json.dump({f'{k[0]}|{k[1]}': v for k, v in rows.items()}, open('/tmp/claude-0/s/310785808759/scratchpad/challenge/M/wf_rows.json', 'w'))

SD = dict(top2=np.sqrt(2 / 16 * 14 / 16), rank=np.sqrt((16 ** 2 - 1) / 12), top5=np.sqrt(0.46485),
          mrank=np.sqrt((43 ** 2 - 1) / 12 / 5 * 38 / 42))
MU = dict(top2=2 / 16, rank=8.5, top5=25 / 43, mrank=22.0)
SIGN = dict(top2=1, rank=-1, top5=1, mrank=-1)  # so that positive z = better than chance


def summarise(lo, hi, label):
    print(f'\n=== {label}: nights {lo + 1}-{hi} ({hi - lo} nights per machine)')
    print(f"{'config':<10s} {'machine':<9s} | top2 hits   z   | ball rank   z   | top5 match  z   | mains rank  z   | pooled z (rank metrics)")
    for cfg in model.CONFIGS:
        zr = []
        for m in model.MACHINES + ('both',):
            if m == 'both':
                a = np.concatenate([np.array(rows[(cfg, x)])[lo - START:hi - START] for x in model.MACHINES])
            else:
                a = np.array(rows[(cfg, m)])[lo - START:hi - START]
            n = len(a)
            z = {}
            for i, k in enumerate(('top2', 'rank', 'top5', 'mrank')):
                z[k] = SIGN[k] * (a[:, i].mean() - MU[k]) / (SD[k] / np.sqrt(n))
            pooled = (z['rank'] + z['mrank']) / np.sqrt(2)
            print(f"{cfg:<10s} {m:<9s} | {int(a[:, 0].sum()):4d}/{n:<4d} {z['top2']:+5.2f} | {a[:, 1].mean():6.3f} {z['rank']:+5.2f} | "
                  f"{a[:, 2].mean():6.4f} {z['top5']:+5.2f} | {a[:, 3].mean():6.3f} {z['mrank']:+5.2f} | {pooled:+5.2f}")


summarise(400, 700, 'DEVELOP')
if len(sys.argv) > 1 and sys.argv[1] == 'confirm':
    summarise(700, T, 'CONFIRM')
    summarise(400, T, 'ALL WALK-FORWARD')
