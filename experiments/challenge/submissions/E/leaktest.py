import numpy as np, lib, analysis, sys, time
_, dates = lib.load('../design.json'); cal = lib.calendar(dates)
rows = np.arange(400, 859); N = int(sys.argv[1])
acc = {}
t0=time.time()
for s in range(N):
    rng = np.random.default_rng(5_000_000 + s)
    data = analysis.fair_history(rng)
    bank, names = lib.build_bank(data, cal, rows=rows)
    for target in ('balls','mains'):
        K = 16 if target=='balls' else 43
        ncol = bank['baloto'][target].shape[2]
        W = np.eye(ncol, dtype=np.float32)
        jit = lib.jitter(859, K)[rows]
        for m in lib.MACHINES:
            rs,_ = lib.evaluate(bank[m][target], W, data[m][target][rows], jit)
            z = lib.z_skill(lib.skill(rs, target), len(rows), target)
            acc.setdefault(target, []).append(z)
print('time', time.time()-t0)
for target in acc:
    Z = np.array(acc[target]); n = Z.shape[0]
    mz = Z.mean(0)*np.sqrt(n); sd = Z.std(0)
    o = np.argsort(-np.abs(mz))[:8]
    print(target, 'n', n, 'overall mean z', Z.mean().round(4), 'sd of z', Z.std().round(3))
    print('  largest |mean z|*sqrt(n):', [(names[target][j], round(float(mz[j]),2), round(float(sd[j]),2)) for j in o])
    print('  max |.| expected ~', 'ncol', Z.shape[1])
