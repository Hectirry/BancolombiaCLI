import json, glob, numpy as np, sys
real = json.load(open('results/real.json'))
sub = json.load(open('results/real_subset.json')) if len(sys.argv) > 1 else None
null = []
for f in ['results/null_a.json', 'results/null_b.json', 'results/t1.json', 'results/t2.json']:
    try: null += json.load(open(f))
    except Exception as e: print('missing', f)
print('fair simulated pairs of machines:', len(null))
keys = [k for k in null[0] if not k.endswith('es_n_eval')]
out = {}
print(f"{'statistic':46s} {'real(all)':>9s} {'real(sub)':>9s} {'null mean':>9s} {'sd':>6s} {'2.5%':>7s} {'97.5%':>7s} {'P(null>=real)':>13s}")
for k in keys:
    v = np.array([x[k] for x in null]); r = real[k]; rs = sub[k] if sub else float('nan')
    ref = rs if sub else r
    p = (np.sum(v >= ref) + 1) / (len(v) + 1)
    out[k] = dict(real=r, real_sub=rs, mean=float(v.mean()), sd=float(v.std()), lo=float(np.percentile(v, 2.5)), hi=float(np.percentile(v, 97.5)), p_upper=float(p))
    print(f"{k:46s} {r:9.3f} {rs:9.3f} {v.mean():9.3f} {v.std():6.3f} {np.percentile(v,2.5):7.3f} {np.percentile(v,97.5):7.3f} {p:13.3f}")
# pooled views of the null
for suf in ['rho_disc_conf', 'ens1pct_conf_z', 'top1_conf_z', 'es_conf_z', 'best_disc_z', 'best_all_z', 'es_disc_z']:
    v = np.array([[x[f'{m}/{t}/{suf}'] for m in ('baloto','revancha') for t in ('balls','mains')] for x in null])
    rv = np.array([(sub or real)[f'{m}/{t}/{suf}'] for m in ('baloto','revancha') for t in ('balls','mains')])
    print(f"NULL pooled {suf:18s} mean {v.mean():6.3f} sd {v.std():5.3f}  | null max-over-4: median {np.median(v.max(1)):5.2f} 95% {np.percentile(v.max(1),95):5.2f} | null mean-over-4: sd {v.mean(1).std():5.3f} | real 4: {np.round(rv,2)} mean {rv.mean():6.3f}  P(null mean>=real mean) {(np.sum(v.mean(1)>=rv.mean())+1)/(len(v)+1):.3f}  P(null max>=real max) {(np.sum(v.max(1)>=rv.max())+1)/(len(v)+1):.3f}")
json.dump(out, open('results/summary.json', 'w'), indent=1)
