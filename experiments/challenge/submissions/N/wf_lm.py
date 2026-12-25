"""In-context prediction with a small pretrained language model (distilgpt2; numbers 1..43 are single tokens).
Balls: the last KB balls as ' 10 10 8 5 ...'; read the next-token distribution restricted to ' 1'..' 16'.
Mains: the last KD draws, each written in a fixed pseudo-random order and closed by ' |'; the first number of a
randomly ordered draw is uniform over the five drawn, so the next-token distribution over ' 1'..' 43' after the
last ' |' is proportional to the marginal P(number in next draw). KB=200, KD=60, fixed in advance.
usage: wf_lm.py <start> <end>"""
import os, sys, time, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["HF_HOME"] = os.path.join(HERE, "hf")
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from common import load, MACHINES, report, shrink_logloss

KB, KD = 200, 60


class LM:
    def __init__(self, threads=2):
        torch.set_num_threads(threads)
        self.tok = AutoTokenizer.from_pretrained("distilgpt2")
        self.model = AutoModelForCausalLM.from_pretrained("distilgpt2", dtype=torch.float32).eval()
        self.num = [self.tok.encode(f" {n}", add_special_tokens=False) for n in range(1, 44)]
        assert all(len(t) == 1 for t in self.num)
        self.num = np.array([t[0] for t in self.num])
        sep = self.tok.encode(" |", add_special_tokens=False)
        assert len(sep) == 1
        self.sep = sep[0]
        self.bos = self.tok.bos_token_id

    def _next(self, seqs):
        ids = torch.tensor(seqs, dtype=torch.long)
        with torch.no_grad():
            logits = self.model(ids).logits[:, -1, :].double()
        return logits

    def balls(self, hists):
        """hists: list of 1-based ball arrays (same length). -> (len, 16) probabilities"""
        seqs = [[self.bos] + [int(self.num[b - 1]) for b in h[-KB:]] for h in hists]
        lg = self._next(seqs)[:, self.num[:16]]
        return torch.softmax(lg, dim=1).numpy()

    def mains(self, hists, n0):
        """hists: list of (i,5) arrays of 1-based numbers; n0 = absolute index of the first row given
        (so the shuffle of a draw depends only on its own night index and machine)."""
        seqs = []
        for mi, h in enumerate(hists):
            s = [self.bos, self.sep]
            off = len(h) - min(KD, len(h))
            for j, row in enumerate(h[-KD:]):
                night = n0 + off + j
                perm = np.random.default_rng(7919 * night + mi).permutation(5)
                s += [int(self.num[v - 1]) for v in np.asarray(row)[perm]] + [self.sep]
            seqs.append(s)
        lg = self._next(seqs)[:, self.num]
        return torch.softmax(lg, dim=1).numpy()


if __name__ == "__main__":
    start, end = int(sys.argv[1]), int(sys.argv[2])
    data = load()
    lm = LM(threads=2)
    balls = {m: np.argmax(data[m]["xb"], axis=1) + 1 for m in MACHINES}
    mains = {m: np.array([np.flatnonzero(r) + 1 for r in data[m]["xm"]]) for m in MACHINES}
    SB = {m: {} for m in MACHINES}
    SM = {m: {} for m in MACHINES}
    t0 = time.time()
    for i in range(start, end):
        pb = lm.balls([balls[m][:i] for m in MACHINES])
        pm = lm.mains([mains[m][:i] for m in MACHINES], 0)
        for mi, m in enumerate(MACHINES):
            SB[m][i] = pb[mi]
            SM[m][i] = pm[mi]
        if (i - start) % 50 == 0:
            print(f"  i={i} {time.time()-t0:.1f}s", flush=True)
    pickle.dump((SB, SM), open(os.path.join(HERE, f"scores_lm_{start}_{end}.pkl"), "wb"))
    if start < 700:
        report("distilgpt2/in-context", SB, SM, data, splits=(("dev 401-700", range(400, min(end, 700))),))
        print("shrink (lam: ball LL, main LL) dev:", {k: (round(a, 4), round(b, 4)) for k, (a, b) in shrink_logloss(SB, SM, data, range(400, min(end, 700))).items()})
