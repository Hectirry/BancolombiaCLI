"""Researcher E — the search on the real design nights. Writes results/real.json and params.npz."""
import json, os, sys, time
import numpy as np
import lib, analysis

HERE = os.path.dirname(os.path.abspath(__file__))
N_RANDOM = 10000


def rules():
    nraw = {"balls": 41, "mains": 43}
    return {t: lib.make_rules(nraw[t], nraw[t] + lib.N_DERIVED, N_RANDOM) for t in nraw}


if __name__ == "__main__":
    t0 = time.time()
    data, dates = lib.load(os.path.join(HERE, "..", "design.json"))
    cal = lib.calendar(dates)
    W = rules()
    out, raw, names, sk_all = analysis.run_history(data, cal, W, do_es=True, keep=True)
    assert len(names["balls"]) == W["balls"].shape[0] and len(names["mains"]) == W["mains"].shape[0]
    out["n_rules"] = {t: int(W[t].shape[1]) for t in W}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)

    # frozen predictor: top 1 % by skill over ALL design walk-forward nights 401-859, per machine/target
    params = {}; frozen = {}
    for (mch, target), (sd, sc, sa) in sk_all.items():
        R = sa.shape[0]; n1p = max(1, int(round(0.01 * R)))
        order = np.argsort(-sa)[:n1p]
        w = W[target][:, order].mean(axis=1)
        params[f"{mch}_{target}"] = w.astype(np.float32)
        n = analysis.C1 - analysis.D0
        r = raw[(mch, target)]
        rse, the = lib.evaluate(r["Z"], w[:, None].astype(np.float32), r["drawn"], r["jit"])
        top = np.argsort(-np.abs(w))[:8]
        frozen[f"{mch}/{target}"] = dict(
            n_rules_in_ensemble=int(n1p),
            in_sample_z=float(lib.z_skill(lib.skill(rse, target)[0], n, target)),
            in_sample_top=float(the.mean()),
            top_weights=[(names[target][j], round(float(w[j]), 3)) for j in top],
            best_single_rule_z=float(lib.z_skill(sa.max(), n, target)),
        )
        # the single features alone (Stage 0), all nights, for the report
        ncol = W[target].shape[0]
        zs = lib.z_skill(sa[:ncol], n, target)
        o = np.argsort(-np.abs(zs))[:5]
        frozen[f"{mch}/{target}"]["strongest_single_columns_all_nights"] = [
            (names[target][j], round(float(zs[j]), 2)) for j in o]
        np.save(os.path.join(HERE, "results", f"skill_{mch}_{target}.npy"), np.stack([sd, sc, sa]))
    np.savez(os.path.join(HERE, "params.npz"), **params)
    json.dump({"names": names}, open(os.path.join(HERE, "names.json"), "w"))
    out["frozen"] = frozen
    out["seconds"] = time.time() - t0
    json.dump(out, open(os.path.join(HERE, "results", "real.json"), "w"), indent=1)
    for k, v in out.items():
        if k != "frozen":
            print(k, v if not isinstance(v, float) else round(v, 3))
    for k, v in frozen.items():
        print(k, json.dumps(v))
