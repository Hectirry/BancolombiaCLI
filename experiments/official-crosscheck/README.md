# The dataset against the operator's own history

Archived run of 2026-12-25. `source.ts` said baloto.com "cannot rebuild the
history". From draw 2081 (2021-05-01) it can: `baloto.com/resultados?page=N`
lists ten rows a page for both games, and `parseOfficialIndexPage` already
read those rows. `crosscheck.ts` walks every page and compares each row with
the draw the dataset holds for that night and game. The dataset is built from
an archive (`resultados-de-loteria.com`), so the two are separate publishers.

| | |
| --- | --- |
| Pages read | 135 with rows (the walk stops at the first empty one) |
| Official rows | 1 344: draws 2081–2752, 2021-05-01 to 2026-12-23, 672 nights × 2 games |
| Identical to the dataset | 1 343 |
| Different | 1 |
| Dataset rows in that range that the site lacks | 0 |

The one difference is Revancha of 2021-06-12 (draw 2093): the operator's index
and its detail page both give **18 19 25 26 43 + 9**; the archive gave
18 25 26 **29** 43 + 9. A press report of that night (Semana) lists
"18, 29, 25, 26, 43" — an ascending list with one entry out of place exactly
where 19 belongs, which is what a mistyped 19 looks like and not what an
extraction order looks like; another results site (lotteryextreme) gives 19.
The second archive the repository can cross-check against no longer parses
(its layout changed: 0 rows read for 2021 and for 2017), so there is no vote
from it.

`crosscheck.ts --fix` settled it with the dataset's own rule for sources that
disagree (`reconcileDraws`: the operator outranks the archive), reading draw
2093 again from its detail page; the disagreement is kept in the dataset's
conflict list. Nothing was typed in by hand. One number in one draw of 2 018
moves no verdict: every figure in `CLAUDE.md` was computed with the 29 and
none of them is sensitive to it (the blind challenge of the same day scored
its lockbox on 2026 nights; the predictors read the 29 in their history).

**The dataset is rebuilt from the archive on a fresh container, so the 29
comes back.** After `baloto update --full`, run

```sh
bun experiments/official-crosscheck/crosscheck.ts /tmp/crosscheck.json 1 200 --fix
```

The 448 nights before draw 2081 (2018-01-03 to 2021-04-28) have no second
source left: the operator's site redirects older draw numbers to the latest
one. At the rate found here (1 in 1 344) one more wrong number among those
896 rows would not be a surprise.

Files: `crosscheck.ts`, `results.json` (the run before the fix).
