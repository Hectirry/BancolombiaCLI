"""Shared analysis: the same numbers for the real history and for simulated fair machines."""
import numpy as np
import lib

D0, D1, C1 = 400, 700, 859          # 0-indexed rows: nights 401-700 discovery, 701-859 confirmation


def run_history(data, cal, W, do_es=True, es_seed=3, keep=False):
    """data: {machine: {balls, mains}} with 859 nights. W: {target: [ncol,R]}.
    Returns a flat dict of statistics (and optionally the raw per-night arrays)."""
    rows = np.arange(D0, C1)
    bank, names = lib.build_bank(data, cal, rows=rows)
    nd = D1 - D0; nc = C1 - D1
    di = np.arange(0, nd); ci = np.arange(nd, nd + nc)
    out = {}; raw = {}
    sk_all = {}
    for target in ("balls", "mains"):
        K = lib.KB if target == "balls" else lib.KM
        jit = lib.jitter(C1, K)[rows]
        Wt = W[target]; R = Wt.shape[1]
        n1p = max(1, int(round(0.01 * R)))
        for mch in lib.MACHINES:
            Z = bank[mch][target]; drawn = data[mch][target][rows]
            rs, th = lib.evaluate(Z, Wt, drawn, jit)
            sd = lib.skill(rs[di], target); sc = lib.skill(rs[ci], target); sa = lib.skill(rs, target)
            sk_all[(mch, target)] = (sd, sc, sa)
            order = np.argsort(-sd)
            key = f"{mch}/{target}/"
            out[key + "rho_disc_conf"] = lib.spearman(sd, sc)
            out[key + "best_disc_z"] = float(lib.z_skill(sd[order[0]], nd, target))
            out[key + "best_all_z"] = float(lib.z_skill(sa.max(), nd + nc, target))
            out[key + "top1_conf_z"] = float(lib.z_skill(sc[order[0]], nc, target))
            out[key + "top10_conf_meanz"] = float(lib.z_skill(sc[order[:10]].mean(), nc, target))
            out[key + "top1pct_conf_meanz"] = float(lib.z_skill(sc[order[:n1p]].mean(), nc, target))
            out[key + "all_conf_meanz"] = float(lib.z_skill(sc.mean(), nc, target))
            # ensemble of the top 1 % on discovery, scored on confirmation
            w_ens = Wt[:, order[:n1p]].mean(axis=1, keepdims=True).astype(np.float32)
            rse, the = lib.evaluate(Z[ci], w_ens, drawn[ci], jit[ci])
            out[key + "ens1pct_conf_z"] = float(lib.z_skill(lib.skill(rse, target)[0], nc, target))
            out[key + "ens1pct_conf_meanrank"] = float(rse.mean() / lib.NDRAWN[target])
            out[key + "ens1pct_conf_top"] = float(the.mean())
            out[key + "top1_conf_top"] = float(th[ci][:, order[0]].mean())
            if do_es:
                pop, fit, n_eval, hist = lib.es_search(Z[di], drawn[di], jit[di], Wt[:, order[:50]],
                                                       target, seed=es_seed)
                rsw, thw = lib.evaluate(Z[ci], pop[:, :1], drawn[ci], jit[ci])
                out[key + "es_disc_z"] = float(lib.z_skill(fit[0], nd, target))
                out[key + "es_conf_z"] = float(lib.z_skill(lib.skill(rsw, target)[0], nc, target))
                out[key + "es_conf_top"] = float(thw.mean())
                rsp, _ = lib.evaluate(Z[ci], pop, drawn[ci], jit[ci])
                out[key + "es_pop_conf_meanz"] = float(lib.z_skill(lib.skill(rsp, target).mean(), nc, target))
                out[key + "es_n_eval"] = n_eval
            if keep:
                raw[(mch, target)] = dict(rs=rs, th=th, Z=Z, drawn=drawn, jit=jit)
        # transfer between the twin machines (same rule, other machine)
        b = sk_all[("baloto", target)]; r = sk_all[("revancha", target)]
        out[f"transfer/{target}/rho_all_all"] = lib.spearman(b[2], r[2])
        out[f"transfer/{target}/rho_Bdisc_Rconf"] = lib.spearman(b[0], r[1])
        out[f"transfer/{target}/rho_Rdisc_Bconf"] = lib.spearman(r[0], b[1])
        nall = nd + nc
        ob = np.argsort(-b[2])[:n1p]; orr = np.argsort(-r[2])[:n1p]
        out[f"transfer/{target}/Btop1pct_on_R_meanz"] = float(lib.z_skill(r[2][ob].mean(), nall, target))
        out[f"transfer/{target}/Rtop1pct_on_B_meanz"] = float(lib.z_skill(b[2][orr].mean(), nall, target))
        # pooled over both machines: discovery on both -> confirmation on both
        pd_ = (b[0] + r[0]) / 2; pc = (b[1] + r[1]) / 2
        out[f"pooled/{target}/rho_disc_conf"] = lib.spearman(pd_, pc)
        op = np.argsort(-pd_)[:n1p]
        out[f"pooled/{target}/top1pct_conf_meanz"] = float(lib.z_skill(pc[op].mean(), 2 * nc, target))
    if keep:
        return out, raw, names, sk_all
    return out


def fair_history(rng, T=859):
    data = {}
    for mch in lib.MACHINES:
        balls = rng.integers(0, 16, size=T)
        mains = np.argsort(rng.random((T, 43)), axis=1)[:, :5]
        data[mch] = dict(balls=balls.astype(np.int64), mains=np.sort(mains, axis=1).astype(np.int64))
    return data


def planted_history(rng, T=859, lift=2.0):
    """Positive control: on both machines, last night's ball (and last night's five mains) are
    `lift` times as likely as the others to come out again."""
    data = {}
    for mch in lib.MACHINES:
        balls = np.zeros(T, dtype=np.int64); mains = np.zeros((T, 5), dtype=np.int64)
        balls[0] = rng.integers(16); mains[0] = rng.choice(43, 5, replace=False)
        for t in range(1, T):
            w = np.ones(16); w[balls[t - 1]] = lift
            balls[t] = rng.choice(16, p=w / w.sum())
            w = np.ones(43); w[mains[t - 1]] = lift
            mains[t] = rng.choice(43, 5, replace=False, p=w / w.sum())
        data[mch] = dict(balls=balls, mains=np.sort(mains, axis=1))
    return data
