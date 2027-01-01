# Three tests from published audits of real ball machines

Archived run of 2026-12-25, on the 1 009 nights a machine of 2018-01-03 to
2026-12-23 (after the correction of `experiments/official-crosscheck/`). Not
part of the CLI; nothing here changes a recommendation.

A survey of how statisticians have audited real mechanical lotteries
(`experiments/challenge/submissions/R/REPORT.md`) turned up two tests the
research registry did not have, and two dates at which the operation of
Baloto changed. `audit.py` runs all three against 20 000 fair histories of
the same length, so no asymptotic law is trusted (the five numbers leave the
machine without replacement).

| Test | What it would catch | Baloto | Revancha | Both | Fair, both | Fair as extreme |
| --- | --- | --- | --- | --- | --- | --- |
| Pair statistic (Genest, Lockhart & Stephens 2002, Canada 6/49): Pearson over the 903 pairs of numbers | two balls that travel together, invisible in single counts | 800.95 | 880.78 | 1 681.73 | 1 785.2 ± 70.2 | 7.0 % as low |
| …the part of it the single counts do not explain | the same, net of the evenness already on the watch list | −29.5 | +29.7 | +0.3 | 0 ± 50.9 | 50.8 % |
| Order statistics (Coronel-Brizio et al. 2008, Mexico's Melate): mean vector of the sorted numbers against 44·i/6, Q = n(ȳ − μ)ᵀV⁻¹(ȳ − μ) | a machine that favours low or high numbers, or a region of the rack | 4.38 | 1.50 | 5.88 | 10.0 ± 4.5 | 82.8 % as high |
| Era split at 2022-05-25 (new operator), main numbers | a different set of balls or machine | 38.16 | 43.49 | 81.65 | 76.0 ± 11.7 | 30.0 % |
| Era split at 2022-05-25, Súper Balota | | 23.87 | 14.51 | 38.39 | 30.1 ± 7.7 | 14.1 % |
| Era split at 2022-09-28 (new studio), main numbers | | 35.80 | 46.87 | 82.68 | 75.9 ± 11.7 | 27.0 % |
| Era split at 2022-09-28, Súper Balota | | 20.01 | 10.55 | 30.56 | 30.1 ± 7.7 | 44.2 % |

Mean of the sorted numbers: Baloto 7.37, 14.45, 21.77, 29.21, 36.82 and
Revancha 7.36, 14.76, 21.98, 29.37, 36.56, against 7.33, 14.67, 22.00, 29.33,
36.67.

**Reading.** Nothing. The pair statistic is low on Baloto (2.7 % of fair
machines as low) only because the single counts are (2.1 %): the two
statistics correlate 0.70 over fair histories, and what the pairs add beyond
the singles sits at the exact middle of the fair distribution. No pair of
numbers travels together. The test that rejected Melate's 6/51 period at
p = 0.006 finds both Colombian machines ordinary. The two operational changes
of 2022 left no mark on either game; the smallest of the eight per-machine
shares is 6.7 % (Baloto's Súper Balota across the change of operator), which
is what the smallest of eight looks like. The earlier scan over every split
point (p = 0.89) had said the same without knowing the dates.

Two audits in that literature cannot be run here: stratifying by ball set and
machine, and testing the order of extraction. The UK publishes both for every
draw; Baloto publishes neither (the regulation requires at least five ball
sets per game, tonight's chosen by a certified generator, and a signed record
of the machines and sets used — which exists and is not published).

```sh
python -I experiments/audit/audit.py <all.json> experiments/audit/results.json 20000 1
```

`<all.json>` comes from `bun experiments/genetic/export.ts <all.json> --since 2018-01-03`
(the history this was run on; the dataset has started on 2017-04-22 since); needs
numpy. Files: `audit.py`, `results.json`.

## Added 2027-01-01: the paper's own table, for Baloto

The owner asked what had been concluded from Genest, Lockhart & Stephens
(2002). The paper was read in full that day (until then the pair test above
had been built from the survey's account of it) and its Table 1 reproduced
for both machines on the whole history (`genest.py`, `genest.json`).

**What the paper says.** Pearson's X² over all subsets of c numbers does not
follow a χ² law, because the numbers leave the urn without replacement: its
limit is a weighted sum of c independent χ² variables, with explicit weights
(for one number, (N − 1)X²/(N − k) is χ² with N − 1 degrees of freedom). On
the first 1 798 draws of Canada's Lotto 6/49 (1982-06-12 to 2001-04-14) the
p-values are 0.104, 0.300, 0.476 and 0.479 for single numbers, pairs, triples
and quadruples: "no serious ground for suspecting a lack of uniformity". With
the bonus number counted as a seventh ball the single numbers give 0.044,
which the authors do not take as evidence. Their caveats: the test is not
designed to detect dependence between successive draws, and a change of balls
or machine needs a test at the known change-point. Nothing in it is about
choosing numbers.

**The same table here.** `genest.py` first reproduces the paper's weights
(215/47 and 903/1081), its mean 1 161 and variance 3 581.69, and the four
p-values above from the X² printed there; it was committed with its expected
result before it read the real draws. 5 000 fair histories per machine.

| Machine | c | Expected each | X² | Limit mean | p (paper, lack of uniformity) | Fair machines as low |
| --- | --- | --- | --- | --- | --- | --- |
| Baloto, 1 085 draws | 1 | 126.16 | 22.48 | 38.0 | 0.984 | 2.0 % |
| | 2 | 12.02 | 785.97 | 893.0 | 0.989 | 1.2 % |
| | 3 | 0.879 | 12 078.1 | 12 331.0 | 0.922 | 7.4 % |
| | 4 | 0.044 | 123 672.1 | 123 405.0 | 0.304 | 71.3 % |
| Revancha, 1 030 draws | 1 | 119.77 | 27.72 | 38.0 | 0.903 | 10.5 % |
| | 2 | 11.41 | 867.22 | 893.0 | 0.692 | 31.6 % |
| | 3 | 0.835 | 12 441.0 | 12 331.0 | 0.268 | 74.6 % |
| | 4 | 0.042 | 124 154.9 | 123 405.0 | 0.076 | 93.0 % |

No lack of uniformity at any level on either machine (smallest p 0.076, the
smallest of eight). The only lean is the other way, and is the watch item:
Baloto's counts are more even than a fair machine usually leaves them, and
its pairs and triples carry that evenness with them (above, the pair
statistic sits at the middle once the single counts are taken out).

```sh
bun experiments/naive/export.ts <sorteos.csv>
python3 -I experiments/audit/genest.py <sorteos.csv> --out experiments/audit/genest.json
```
