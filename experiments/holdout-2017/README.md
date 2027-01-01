# The 2017 nights: a holdout nobody had read

Archived run of 2026-12-25. Not part of the CLI; nothing here changes a
recommendation. **The nights were merged into the dataset the same day, at the
owner's request, after this run** (`FORMAT_START_DATE` is now 2017-04-22);
what follows is the one reading of them as a holdout, made before that.

The game of five of 43 plus one of 16 began on Saturday 2017-04-22, not in
2018 (press of 19 April 2017; the archive agrees: the 31 Baloto rows before
that date all carry a sixth number above 16, none after it does). The dataset
starts on 2018-01-03, so 73 Baloto nights and — as far as the archive goes —
18 Revancha nights (from 2017-11-01) of the same game had never been read by
any tool here. `fetch.ts` saves them to `nights-2017.json`, apart from the
dataset.

They come before the dataset, so no rule can be replayed walk-forward into
them. What they can judge is any claim that the machines have a *lasting*
preference: let 2018–2026 "predict" 2017. The six tests were written in
`holdout.py` before any statistic was computed on these nights.

| Test, judged on 2017 | Baloto (73) | Revancha (18) | Both (91) | Chance | z, both |
| --- | --- | --- | --- | --- | --- |
| A. Súper Balota in the two most drawn of 2018–2026 | 13 | 5 | 18 | 11.4 | +2.10 |
| A. …in the three most drawn | 18 | 6 | 24 | 17.1 | +1.86 |
| A. Mean rank of the ball drawn, most drawn first | 8.42 | 6.83 | 8.11 | 8.5 | +0.81 |
| B. Five most drawn numbers, matches a draw | 0.5479 | 0.5000 | 0.5385 | 0.5814 | −0.60 |
| B. Five least drawn numbers, matches a draw | 0.6301 | 0.7222 | 0.6484 | 0.5814 | +0.94 |
| B. Mean rank of the numbers drawn, most drawn first | 22.42 | 23.08 | 22.55 | 22 | −0.99 |

Baloto alone, against 20 000 fair 2017s:

| Test | Real | Fair | Fair at or below |
| --- | --- | --- | --- |
| C. Correlation between the 43 counts of 2017 and of 2018–2026 | −0.091 | 0.001 ± 0.154 | 27.5 % |
| D. Pearson statistic of the 43 counts, 2017 alone | 36.30 | 41.94 ± 9.01 | 28.3 % |
| D. …of 2018–2026, then with 2017 added | 25.49 → 24.83 | 42.00 ± 9.13 | 1.6 % (was 2.1 %) |
| E. Súper Balota 10 | 5 | 4.56 | exact two-sided p = 0.81 |
| F. Numbers shared with the draw two before | 0.6197 | 0.5814 ± 0.0815 | 71.4 % |

**Reading.**

- **The most drawn balls (A).** The one test that leans: the two balls each
  machine drew most in 2018–2026 (11 and 13 on Baloto, 3 and 12 on Revancha)
  came out 18 times in 91 draws of 2017 against 11.4. z = +2.10, one of six
  families of tests, the family threshold is 2.64, and the mean rank next to
  it is +0.81. It cannot be an effect of that size: those balls were chosen
  *because* they came out most in 2018–2026 and even there, with the
  selection in their favour, their rate is 15.1 % and 14.3 % — in 2017 it was
  17.8 % and 27.8 %. Whatever is above 15 % is luck on any reading. With 2017
  added, Baloto's ball 11 would stand at 84 of 1 082 (z = +2.06, the largest
  of sixteen needs 2.96). It leans towards the order rule 4 already makes the
  code's default — highest posterior first — and says nothing that rule 4
  does not: the Bayes order, gap inside noise.
- **Evenness (B, C, D).** Same direction as the watch item, nothing more: the
  numbers least drawn later came out a little more in 2017 (+0.94) and the
  most drawn a little less (−0.60); the counts of the two periods correlate
  −0.09 (fair ±0.15). Adding 2017 leaves Baloto as even as before (1.6 % of
  fair machines against 2.1 %); a fair 2017 leaves it there one time in four.
  Neither confirmed nor dissolved. 73 nights could not do either.
- **The two hints that had a direction to bet on are gone.** Súper Balota 10,
  hot in Baloto's last 200 draws, came out 5 times against 4.6. The shortage
  of numbers repeating from two draws earlier (0.5214 on Baloto, z = −2.77 in
  `experiments/dispersion/`) is 0.6197 here — the other side of chance.

Having been read, these nights were no longer a holdout for these six
questions, and the owner had them merged on 2026-12-25: Baloto 1 082 draws
from 2017-04-22, Revancha 1 027 from 2017-11-01. Revancha starts 55 nights
later than Baloto because the archive has no Revancha before November 2017;
another source for those draws has not been found.

```sh
bun experiments/holdout-2017/fetch.ts experiments/holdout-2017/nights-2017.json
python -I experiments/holdout-2017/holdout.py <all.json> experiments/holdout-2017/nights-2017.json experiments/holdout-2017/results.json 20000 5
```

`<all.json>` comes from `bun experiments/genetic/export.ts <all.json> --since 2018-01-03`; needs
numpy. Files: `fetch.ts`, `nights-2017.json`, `holdout.py`, `results.json`.
