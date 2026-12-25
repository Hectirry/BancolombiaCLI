# Blind challenge — protocol for every researcher

## Context
The owner of the repository `/home/user/BancolombiaCLI` plays Baloto (Colombia): five main numbers
from 1..43 plus one "Súper Balota" from 1..16, drawn from a separate machine. "Revancha" is a second,
independent draw the same night with the same format. Draws are on Wednesdays and Saturdays (and,
recently, Mondays).

The repo holds a long study. Read the section "research registry" of
`/home/user/BancolombiaCLI/CLAUDE.md` first: dozens of prediction methods were replayed walk-forward
and every one landed inside noise. The owner has now given free rein to try genuinely different
ideas. You own ONE research line (given in your brief). Push it as hard and as honestly as you can.

## The data you may use
`/tmp/claude-0/s/310785808759/scratchpad/challenge/design.json`
`{"baloto": [{"date","main":[5 ints],"super":int}, ...], "revancha": [...]}` — nights 1–859,
2018-01-03 to 2026-01-07, oldest first; index i of one list is the same night as index i of the other.

## The lockbox (why the rules below exist)
The 150 nights after 2026-01-07 are a lockbox. You must not see them. The coordinator will run your
frozen predictor on them. The whole value of the exercise is that your method never touched those
nights. Therefore:
- Use ONLY `design.json`. Do not open any other file that contains draws (anything under
  `~/.bancolombia`, the repo's `data/` and `experiments/*/results`, other JSON files in the
  scratchpad, the `private/` folder next to this file), do not fetch results from the web, and do not
  run repo commands that load the dataset (`bun src/index.ts baloto ...`, the scripts under
  `experiments/`). Reading the repo's source code and docs for ideas is fine.
- The honest expected result is nothing. A well-made null is a good deliverable. Do not tune until
  something looks significant: whatever you tune on the design nights is judged on the lockbox anyway,
  and every extra thing you try raises the bar (count them and report the count).

## Deliverables, inside your own directory only
1. `predict.py`, called as `<python> predict.py <history.json>`. `history.json` has the format of
   `design.json` and holds nights 1..t−1 for some t ≥ 860 (so it is design.json plus later nights).
   It prints exactly one JSON object to stdout:
   `{"baloto": {"balls": [16 ints], "mains": [43 ints]}, "revancha": {"balls": [...], "mains": [...]}}`
   Each list is a full ranking, most likely first, for the NEXT night's draw on that machine.
   Requirements: deterministic (fix seeds); stateless (it may read fixed parameter files in your
   directory that you produced from the design nights, nothing else); at most 15 s per call on one
   core; no network. Interpreter: `/tmp/claude-0/s/310785808759/scratchpad/challenge/venv/bin/python`
   has numpy, scipy, scikit-learn, PyWavelets, statsmodels. If you need anything else, create your own
   venv inside your directory and say which interpreter to use.
2. `REPORT.md`, short: the idea; what you tested on the design nights, with numbers, the chance
   baseline and a z or p for each, and how many things you tried in total; what `predict.py` does;
   your honest forecast for the lockbox. If your brief includes closing OPEN items of the registry,
   give their numbers with a fair-machine Monte Carlo baseline.

## How the lockbox is scored (so you know what is rewarded)
For every lockbox night and each machine: whether the drawn ball is in your top 2 (chance 2/16); the
rank of the drawn ball (chance mean 8.5); how many of your top 5 mains were drawn (chance 25/43 a
draw); the mean rank of the five drawn mains (chance 22). Bonferroni over all submissions and metrics.

## Validation inside the design nights
Walk-forward only: the pick for night t is built from nights before t. Suggested split: develop on
nights 401–700, confirm once on 701–859, then freeze.

## Rules
- Read-only on the repository: no edits, commits or pushes, no ledger commands, nothing written under
  `~/.bancolombia`.
- Write only inside your own directory. Do not spawn other agents.
- Five researchers share 4 cores: at most 2 processes at a time, and keep any single computation
  under about 10 minutes. Aim to finish in about 25 minutes.

## Final message (short, plain text)
The interpreter and path of `predict.py`; your findings in 5–10 lines with the key numbers; how many
things you tried; your forecast for the lockbox; anything that surprised you.
