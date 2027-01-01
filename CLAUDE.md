# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

Bun + TypeScript. `bancolombia` CLI (`commander`) plus an MCP server. Run
tests with `bun test`; typecheck with `bunx tsc --noEmit`. The Baloto study
lives in `src/baloto/`, its commands in `src/commands/baloto.ts`, and the
dataset on disk at `~/.bancolombia/baloto-draws.json` (not committed).

## Baloto: the Súper Balota model has ONE objective

`baloto super` (`src/baloto/superball.ts`) exists to answer exactly one
question: **how to maximise the probability of matching the Súper Balota.**
Nothing else. This was decided by the owner of the repository, twice, after
two versions drifted. Do not drift it again.

Rules that follow from that objective, all of them measured:

1. **Payout is not a criterion.** Not prize size, not co-winners, not
   crowding, not return-to-player. If a change to `superball.ts` or to the
   `super` command is justified by "it pays more", it does not belong there.
   The payout-optimising tools are `pick`, `ev` and `realized`; keep them
   separate.
2. **The only lever on the objective is coverage.** N tickets carrying N
   *distinct* Súper Balotas hit with probability exactly N/16 — 6.25 %,
   12.5 %, 18.75 %, 25 % … 100 % at sixteen. This holds with no assumption
   about the machine. Never repeat a ball across tickets.
3. **No selection rule beats that.** A walk-forward tournament over 573 draws
   (`scoreSuperRules` over `standardSuperRules` + `algorithmSuperRules`) has
   tried highest posterior, lowest posterior, hot-last-100, most overdue,
   Markov successors, avoid the recent, repeat the recent, fixed 1-2-3,
   least-played, a logistic regression on lag features and a periodogram
   projection, plus a two-state hidden-Markov predictive and the "persist"
   streak rule: every one lands inside the noise band around N/16 (574 draws,
   thirteen rules; best "cold" z = +1.54, worst "fixed 1-2-3" z = −1.67).
   Since 2026-10-06 the tournament also enters five **meta-rules**
   (`src/baloto/meta.ts`, nested walk-forward: each reads only the base
   rules' record on draws before the one it predicts): follow the leader,
   Bayesian average of rules (β = 0.5, 1), contrarian to the leader, and a
   recency ensemble. Eighteen rules, Bonferroni |z| > 2.99: follow the leader
   112/575 (z = +0.45), both averages +0.45/+0.23, contrarian −1.05, recency
   ensemble 129/575 (z = +2.26, the field's best, and exactly what a fair
   machine hands the best of fourteen rules in 24 % of histories — Monte
   Carlo, 200 fair tournaments, median best |z| 1.90). Nothing clears.
   No ball is distinguishable from 1/16 once all sixteen intervals are read
   simultaneously (Bonferroni over 16: Φ⁻¹(1 − 0.025/16) = 2.9552, computed by
   `bonferroniZ`; an earlier hard-coded 2.8945 was a 6 % family level and was
   caught in audit — exact Beta quantiles are used now, `numeric.ts`).
   Since 2026-11-21 the tournament also enters four **online learners** —
   the algorithms sequential-prediction theory gives for "learn from every
   miss" — appended after the meta-rules so nobody else's record moves:
   tracking the best rule with fixed share (Herbster–Warmuth, `meta.ts`,
   η = 0.5, share 1/50), context-tree weighting to depth 2, Bayesian online
   change-point detection (hazard 1/200) and Thompson sampling
   (`src/baloto/online.ts`); every parameter fixed in advance, none tuned.
   Twenty-eight rules, |z| > 3.12, 594 draws. Baloto with 3 balls: tracker
   120 (z = +0.91), CTW 119 (+0.80), change-point 108 (−0.35), Thompson 104
   (−0.78); with 2 balls +1.58, −0.16, −0.65, −1.27. Revancha as
   replication: −0.99, −0.35, −0.35, +0.17 with 3 and −1.89, −0.16, −0.78,
   +0.22 with 2 — the tracker's sign flips between the two machines.
   Nothing clears. Any new rule must be entered in that
   tournament and clear its Bonferroni threshold before it changes a
   recommendation.
4. **The order among equally likely balls is the objective's own tiebreak:
   highest posterior mean first.** That is the Bayes action for a pure hit
   objective, and the report must say in the same breath that the gap is
   inside noise. `--tiebreak crowd` (least-played balls) is opt-in only,
   because it is a payout criterion — it never becomes the default.
   `--tiebreak tracker | ctw | changepoint | thompson` hands the order to one
   of the online learners of rule 3. That is a hit-side order, not a payout
   one, and it is still only an order: a distinguishable ball comes first
   whatever the learner says (`planSuperCoverage`, option `order`), the
   probability printed is the same N/16, and the report names the learner
   with its z and the threshold and says it is not a prediction. The code
   default stays the posterior mean. **Which order the owner is handed:** the
   posterior order is 11-13-7 on every night since September, because the
   all-time count barely moves — and the owner objected to exactly that three
   times (2026-10-24, 2026-11-16, and 2026-11-20: "siempre me das las mismas
   combinaciones por que no aprendes de los desaciertos e intentas algoritmos
   nuevos e innovadores"). Since 2026-11-21 the tickets handed to the owner
   take `--tiebreak tracker`, which re-weights the rules after every draw and
   changed its pair on 15 of the last 16 nights (39 of the last 60). It costs
   no probability and buys none; say both. If the owner asks for the fixed
   balls back, drop the flag.
5. **The five main numbers are free, and chosen by structure only.** The
   Súper Balota objective does not constrain them and every quintet is
   exactly as likely as every other. They are filled by `optimiseCoverage`
   (`coverage.ts`): disjoint tickets up to eight — two tickets can only both
   reach three matches if they share numbers, so sharing none makes those
   events exclusive and "win anything" reaches its exact maximum (20.58 %
   with 3 tickets, against 20.49 % at overlap 2 and 19.36 % for three copies)
   — minimal-overlap designs beyond, seeded random within that. **No
   popularity, "typical shape" or payout criterion touches them.** An earlier
   version filled them from `pick` (least-played combinations); the owner
   ruled that out on 2026-10-07 — reducing co-winners is not the objective.
   The report says the main numbers are free.
6. **Revancha is coverage, the same kind as rule 2.** It is a complete second
   draw the same night (5 of 43 + 1 of 16, independent: `regime` p = 0.25) in
   which the ticket's numbers play again for $3.000 on top of $6.000. N
   tickets with distinct balls and Revancha hit the Súper Balota at least
   once with probability exactly 1 − (1 − N/16)² (`nightCoverage`, Monte
   Carlo-verified): 23.44 % for two tickets with Revancha against 18.75 % for
   three without, the same $18.000; "win anything" 25.72 % against 20.58 %.
   The per-peso edge is n(8 − n)/256, so Revancha buys more hit than extra
   tickets up to seven, ties at eight and loses beyond. This is a hit
   criterion with no assumption about either machine; the report shows both
   routes side by side and never mentions what a Revancha hit pays
   (`docs/ESTRATEGIA.md` rule 2 is the payout view, and stays separate).

When asked for "combinaciones para hoy", run
`bun src/index.ts baloto super -n 3 --seed <n> --tiebreak tracker --record`
and report
the coverage probability (N/16), P(win anything) from the budget curve, the
balls, and the honest caveat in rule 4. If the owner is spending a fixed
budget, say what the same pesos buy with Revancha (rule 6) and add
`--revancha` so the ledger scores both draws. What the owner has actually
been playing since 2026-10-24 is `-n 2 --revancha` ($18.000, 23.44 %), and
since 2026-11-16 the seed is the first one, counting up from the date
(MMDD), whose tickets all have a typical amplitude (max − min between 24 and
35; `bun experiments/amplitude/seed.ts <MMDD> 2` prints it): the owner finds
the other shapes senseless, every quintet is equally likely, and the tickets
stay disjoint, so rule 5 holds. A second proposal for the same night takes
the next such seed and replaces the first in the ledger, whatever the
tiebreak (one `super/*` entry per night, `modelFamily`); say why in the entry
with `--note`. When tickets of other families are on record for that night,
pass their main numbers to the same script with `--avoid "n n …"`, so that
the new pair shares none with them (rule 5 read across entries). The balls
of a second proposal are the same as the first unless a draw came in between
— say so, and that whoever already bought the first pair gains nothing by
buying the second. First use: 2026-12-26, seed 11346 (the plain next seed,
1242, shared five numbers with the judgment and agent tickets).
Do not present RTP, breakeven jackpot or co-winner figures alongside it
unless asked; the owner has said that reads as optimising payout again.

Since 2026-12-08 the owner also has a numbered list of 1 000 simulated draws
(`experiments/balotera/results/sorteos-1000-2026-12-08.txt`, written by
`experiments/balotera/sorteos.ts` from operating-system entropy and committed
before he chose from it). When he names a draw number, hand him that line
exactly as it stands. It is his own way of choosing among equally likely
tickets — the simulator's automatic — not a recommendation of the model: say
so in one line, not a lecture. If he plays it, record it in the ledger under
its own family, never `super/*`
(`bun src/index.ts baloto record --model sim/owner-pick --ticket "n n n n n + s" [--ticket …] --revancha --note "…"`,
which refuses a mistyped ticket and a `super/*` label), back the ledger up,
and keep rule 2 in view: next to another ticket, the two Súper Balotas should
differ. First use: draws 777 and 536 for 2026-12-09.

On 2026-12-26 he asked for the same with the choice made for him and proof of
it ("haz 100 simulaciones y elige 1 aleatoriamente dame evidencia"). The
proof is an order of events anybody can check: write the list with
`sorteos.ts`, commit and push it with its sha256 and with the rule naming a
round of the public drand beacon that has not been published yet (a few
rounds ahead, 30 s each: `https://api.drand.sh/public/latest`), then read
that round and take (randomness as an integer) mod N, plus 1. The files are
`experiments/balotera/results/sorteos-100-2026-12-26.{txt,json,eleccion.md}`;
round 6763591 picked draw 27, 03 06 07 23 32 + 16, recorded under
`sim/random-pick`. Say in one line that the evidence shows nobody chose the
number, not that the number will come out.

Since 2026-12-13 the owner also asks, some nights, for a combination "by your
own rules and criteria", the rules above set aside for that prompt. That is a
ticket by judgment: its own ledger family (`judgment/own-criteria`, recorded
with `baloto record`), never `super/*`, and never a reason to touch `super`.
`bun experiments/judgment/ticket.ts` builds it, so that it is the same three
steps every time and the ledger scores a rule instead of a mood. (1) Coverage
against the night comes first, and is the only step that is not a tie-break:
a Súper Balota and five numbers that no ticket already on record for that
night carries — rules 2 and 5, read across entries. The first judgment ticket
(04 05 08 25 32 + 10 for 2026-12-14) repeated the routine ticket's ball: two
tickets with Revancha at 12.11 % where 23.44 % was on offer. The owner asked
for a new one the same evening and 14 27 33 36 42 + 13 replaced it. (2) The
ball: the highest change-point probability summed over both draws. (3) The
numbers: the most drawn over both machines, with a typical amplitude. Steps 2
and 3 are an order among equals: replayed walk-forward on 604 nights
(`ticket.ts replay`) the first ball of that order hit on 57 nights against
73.1 expected (z = −2.01), the second on 76 (+0.36), and the numbers matched
0.5695 a draw against 0.5814 (z = −0.60). So say in one line that only the
coverage is real, and give the exact figures next to the tickets he already
holds, which the script prints. The evidence moves slowly: with nothing else
on record it still returns 04 05 08 25 32 + 10. A second request for the same
night replaces the first in the ledger (one entry per family); say why in the
note.

Since 2026-12-24 the owner also asks, some nights, for agents to give him a
combination each "by their own criteria" ("despliega agentes"). Three rules
are archived in `experiments/agents/` (recent form, return hazard at the
current absence, typical layout with the best company), each fixed before its
replay and each inside noise on 609 nights (ball z −1.67, +0.81, −1.08; mains
+0.54, −0.43, −0.93). Run them in order, each excluding every ball and number
of the tickets on record for the night and of the agents before it — that
coverage is the only real part — and record the tickets as one entry under
`agents/own-criteria`, never `super/*`. Give the exact coverage of the night
with them and say in one line that the rules are an order among equals. First
use: 02 16 23 29 37 + 06, 15 22 27 33 42 + 14 and 01 18 21 34 36 + 07 for
2026-12-26.

On 2026-12-26 the owner asked whether the thing to look for is simply a
random combination, with nothing steered toward "the winners or the most
likely". The answer is yes — it is what every measurement here says — and
`bun experiments/random/ticket.ts 2 --balls "<balls on record for the night>"`
draws one from operating-system entropy: balls without replacement among
those no ticket on record carries, no number shared between its tickets,
nothing else looked at, one run taken as it comes. Its own ledger family
(`random/os-entropy`, recorded with `baloto record`), never `super/*`. Say in
one line that it is exactly as likely as any other ticket and that the only
real part is that the balls differ (two balls drawn independently coincide
one time in sixteen, and the night drops from 23.44 % to 12.11 %). It is an
alternative to the routine pair, not an addition, unless he says he is buying
both. First use: 03 18 20 37 43 + 05 and 04 09 22 27 38 + 13 for 2026-12-26.
Whether random becomes what he is handed by default is his decision (rule 4);
until he says so the routine command stands.

The same evening he asked for "other strategies that players use to hit,
like the random one or the least likely combinations".
`bun experiments/strategies/ticket.ts <frias|atrasadas> [2]` holds the ones
that read the history — the least drawn over both machines, and the longest
absent from both draws — each an order of balls and numbers read off the same
way: the first balls that no ticket on record for the night carries (the only
real part), the five best-placed numbers with a typical amplitude, the next
five sharing none. Replayed walk-forward on 627 nights (`ticket.ts replay`),
two tickets with Revancha: cold balls 136 nights against 147.0 (z −1.03),
numbers +0.49 and +1.57; overdue balls 153 (+0.57), numbers −0.58 and +1.28.
Each strategy has its own ledger family (`cold/least-drawn`,
`overdue/longest-absent`: the ledger keeps one entry per family per night, so
two strategies never share a family), never `super/*`. Say in one line that
any pair with distinct balls is 23.44 % with Revancha and that the strategies
are alternatives to each other and to the routine pair: they add coverage
only if he buys more tickets. A new strategy goes into `STRATEGIES` and
through `replay` before a ticket is handed. First use: 06 11 17 31 38 + 15
and 13 21 23 24 41 + 02 (cold), 07 09 32 36 41 + 16 and 11 17 24 38 43 + 08
(overdue) for 2026-12-26. He then asked to look for more strategies "of the
opposite kind", and two went in after a search of what players and the
literature describe: `recientes`, what came out last (players stay away from
numbers that have just won; this is the overdue order reversed), and
`seguidas`, the shape players avoid — three or more consecutive numbers,
3.16 % of all tickets, the rest and the ball at random. Replay, same 627
nights: balls 145 (z −0.18) and 139 (−0.75) against 147.0; numbers −0.21 and
+1.07, +1.07 and +0.78. The real draws show three consecutive numbers 76
times in 2 109 against 66.6. Families `recent/just-drawn` and
`runs/three-consecutive`; first use 02 16 18 19 28 + 12 and
06 20 29 37 40 + 11, 09 18 32 33 34 + 09 and 23 29 40 41 42 + 04, which put
all sixteen balls on record for that night. The best-known opposite strategy,
playing what the crowd does not play, moves no hit probability — it is the
payout side (`pick`), and stays there (rule 1). The shelf that night: routine
(tracker order), judgment (most drawn), three agents, random, cold, overdue,
just drawn, consecutive.

On 2026-12-30 he asked for the numbers "using all your potential to do this in
a different way". `experiments/council/council.py` lets the five frozen models
of the blind challenge vote together (equal weights, both draws, distinct
balls, disjoint numbers); the rule was committed before its replay: 41 nights
with the ball in 152 against 35.6 (z +1.03), numbers +0.19 and −0.06. Family
`council/five-models`, never `super/*`; pass the balls and numbers on record
for the night with `--balls` and `--avoid`. Say that it is an order among
equals. The same evening he asked whether the automatic ticket picks
non-winning numbers on purpose: no — it is sold before the balls are drawn, and
the country's winners come in the proportions of chance in every tier (35
jackpots against 36.5 over 1 817 draws; `tiers.py`).

The same night he asked for "an analysis with everything learned, and an
agent that has not learned to try to win". The analysis is
`docs/ANALISIS-2026-12-30.md` (Spanish, for him). The agent: agents started
here carry this file in their context — probed before the launch, the
general-purpose and catch-all types had it, `Explore` did not — so it was an
`Explore` agent on the session's model, given the cleaned history as a CSV
(`experiments/naive/export.ts`) and nothing else. In eleven minutes and about
130 tests it reached the registry's verdict alone: no usable signal, play for
coverage, two distinct balls and ten distinct numbers; it met the same flukes
(too-even counts, Baloto's lag-2 shortage z −2.63, Baloto against the previous
night's Revancha z −2.32). Its script (`experiments/naive/script.py`, SHA-256
checked against its report) draws the pair by a hash of the history among
numbers above 31 — a crowd criterion, the payout side, its own choice and
never `super`'s (rule 1). Replay (`replay.py`), 629 nights: 149 nights with
the ball against 147.4 (z +0.15), numbers +0.27 and +1.35. Family
`naive/fresh-agent`; tickets for 2027-01-02, as handed in:
33 35 36 39 42 + 13 and 32 37 38 40 43 + 14. Two things it taught about the
tooling: export draws through `drawsFor`, never from the raw file (the raw
file keeps the archive artefacts of 2022-11-10); and `baloto record` files a
ticket against the draw after the last one in the dataset, so between a draw
and its publication it would stamp the night just played — update first, and
if the result is not out, record after it is.

On 2026-12-31 he asked for "a dispersion analysis, like the one of the planes
that came back from the Second World War" — Wald's survivorship argument:
look where the holes are missing. `experiments/wald/wald.ts`, fixed and
committed before its first run on the real draws: triples never drawn over
both machines 2 188 against 2 222.0 ± 36.4 (17.9 % of fair histories as few),
quadruples 113 316 against 113 275.0 ± 20.9 (2.7 % as many, the smallest of
eleven cells against 0.45 %); a walk-forward ticket built from the least-hit
triples matched 0.5889 a draw (z +0.39) and the most-hit one 0.5770 (−0.23)
over 630 nights; a planted blind zone is found at z −3.3 to −7.3. No zone
without holes, and 99.78 % of the quintets have never come out only because
2 115 shots cannot reach them. The survivors are in the fleet: the best of a
million fair players shows the ball on 41 % of nights against 23.4 %, and
every documented case of a beaten lottery was prize rules, a readable ticket,
a biased wheel or fraud — never a ball machine predicted. `impactos.png`
(`chart.ts`) is the picture he was sent. The next day he asked for "the ticket
with combinations that never came out". Building it showed that the rule
above adds one number at a time and misses the minimum, so `least-hit-exact`
went in (every quintet looked at; tie-breaks written before its replay): no
quintet is left whose ten triples were never drawn — each of the 962 598 has
shared three numbers with some draw, three of them only once. Replay, 630
nights: 0.6222 matches a draw (z +2.13 against 2.64 for six cells; 2 of 40
fair machines show as much; its tie-break is the cold strategy at the level
of pairs, the evenness watch item again), ball 79 against 78.8. Family
`wald/least-hit`, never `super/*`:
`bun experiments/wald/wald.ts --sims 50 --balls "<balls on record>" --avoid "<numbers on record>"`
prints it on the `least-hit-exact` line. First use: 12 18 23 24 30 + 15 for
2027-01-02. Say that a clean ticket does not exist, which one this is, and
that it is an order among equals.

On 2027-01-01 he asked for the other half — "review the hits, the probable
combinations, whether there are patterns in the combinations, in the groups…
with different thinking" — and which statistical models reinforce such a
search. `experiments/patterns/`: a battery of eight models (exact law of six
shapes, the typical class, principal components, association mining, the
distances inside a draw, carry-over with neighbours, twin draws, a two-class
latent model), committed with its prediction before the real run: 33 cells,
none below 0.05, smallest p 0.063 (pairs of draws sharing four numbers, 481
against 441.1 ± 21.1). The typical-shaped quintets are 31.3 % of all and were
30.6 % of the draws; their tickets match 0.5815 a draw. And two blind hunters
(`Explore`, only the draws to 2024-11-30) found, apart, the same three leans
— numbers with the same final digit together (0.852 pairs a draw against
0.797), Baloto avoiding the previous night's Revancha (0.508 against 0.581),
Súper Balota 11 on Baloto (70 of 785) — which on the 600 draws they never saw
came to 0.828 (z +0.95), 0.589 (+0.19) and 14 of 300 (−1.16). Ten claims,
none past |z| 1.2. What to tell him: common shapes exist, and are common
because more combinations have them; a pattern found by looking has to show
again on draws it has not seen, and none did. `formas.png` is the picture he
was sent. `Explore` agents carry no project file, but the harness hands them
a few of the owner's recent messages as background; they say so when asked.

## Baloto: "have you tried machine learning?" — yes, it is measured

`baloto algorithms` (`src/baloto/algorithms.ts`) runs the predictors that
sound like statistics — Markov transitions, pairwise affinity, k-nearest
neighbours, the delta system, a per-ball logistic regression on lag features,
a periodogram projection and their ensemble — walk-forward through
`backtest()` against 5·5/43 = 0.581 matches per ticket, plus Fisher's g-test
for periodicity on every ball with a Bonferroni threshold. On 973 real draws
every algorithm sits inside ±1.7 z, every logistic coefficient (true MLE by
IRLS, with standard errors) is within one standard error of zero, and no ball
has a significant cycle (sharpest ball 33, Fisher p = 0.027 vs 0.0012). An
earlier claim of "coefficients within ±0.01" described an under-converged
optimiser with an over-strong ridge, not the data; the conclusion is the same. A new predictor goes in
`algorithmStrategies()` and is judged there before anything is said about it.

## Baloto: research registry — every mathematical area considered, and its verdict

Written 2026-10-04 after a deliberate survey of what else mathematics offers
for predicting a 5-of-43 + 1-of-16 draw. The point of this list is that the
next person with "but have you tried X?" finds X here with a verdict and a
number, or finds where X must be entered to get one. Status codes:
**TESTED** (run on the 974 real draws, result given), **ENTERED** (lives in a
standing tournament and is re-scored every run), **N/A** (the mathematics
itself says it cannot help, with the reason), **OPEN** (worth running, not yet
run — enter it through the tournament, never through the recommendation).

### The history the figures were computed on

Every figure in this file dated before 2026-12-25 was computed on a history
that began on 2018-01-03. That day the owner had the 2017 nights of the
current game merged (it began on 2017-04-22): Baloto 1 082 draws, Revancha
1 027 (the archive has no Revancha before 2017-11-01), 1 027 nights with both.
The dated figures are left as they were written; they are records of what
was measured then. What the same tools say on the merged history, 2026-12-25,
with no verdict changed:

- `stats`: Baloto and Revancha each 7/7 compatible with fair; Súper Balota
  χ² 13.8 (p = 0.54) and 13.5 (p = 0.56); main numbers 22.5 and 26.8 against
  37.8 (1.7 % and 8.2 % of fair machines as even — the watch item, unchanged).
- `super`, 28 rules, |z| > 3.12, two balls: Baloto over 682 draws from −1.30
  to +2.06 (recency ensemble; tracker −0.49); Revancha over 627 draws from
  −1.98 (tracker) to +1.40 (most overdue). The posterior order is still
  11-13-7 (three balls: +0.80).
- `algorithms`, main numbers: −1.17 to +0.79; sharpest cycle ball 28,
  p = 0.021 against 0.0012.
- `regime`: i.i.d. over the two-state HMM by 113.5 nats of BIC; Baloto ×
  Revancha on 1 027 nights χ² = 241.1 (p = 0.22), same ball 51 times against
  64.2.
- The judgment tool with nothing on record still returns 04 05 08 25 32 + 10,
  and the routine tickets already on record for 2026-12-26 are what the
  merged history gives too.

### The theorem that frames everything

Under exchangeability (de Finetti), the probability that a *fixed* ticket
matches k numbers is the same for every ticket, and no function of the past
changes the distribution of the next draw. Every technique below is therefore
a test of **non-exchangeability** — memory, drift, or physical asymmetry. If
none is found, the hit probability of any selection is a combinatorial
constant and only *coverage* (how many distinct outcomes the tickets span)
can move it. That is why rules 2 and 5 above are exact and everything else is
a tiebreak.

### Probability & statistics
| Area | What it would catch | Status |
| --- | --- | --- |
| Frequentist uniformity (χ², Monte Carlo p, without-replacement correction) | a loaded ball | TESTED `stats`: 7/7 compatible with fair; Súper χ²(15)=14.6, p=0.48 |
| Memory of absence ("due" numbers: are those absent longer likelier?) | overdue or recently-seen numbers being favoured | TESTED `stats` `due-numbers`, **corrected 2026-11-16**: the statistic is now the mean overdue mid-rank of the drawn numbers, exactly 22 on a fair machine — Baloto 22.18 (p = 0.29), Revancha 22.01 (p = 0.96), 992 draws each. Until then it was the mean gap between appearances, which telescopes to Σ(last − first)/(5n − 43): a function of how the history begins and ends, blind to the rest (identity checked to 1e-9 on both machines). It flagged Revancha at p = 0.0024 because all 43 numbers appeared in its first 20 draws of 2018 (Σ first index 238 against 327 ± 36, p = 0.004) — a fact about January–March 2018, not about overdue numbers. Gap variance over the whole history: Baloto z −0.98, Revancha +0.56. |
| Amplitude (max − min) of a draw, and tickets shaped by it | a "typical-looking" ticket being likelier, or one draw's spread predicting the next | TESTED 2026-11-16 (`experiments/amplitude/`): exact law P(r) = (43 − r)·C(r − 1, 3)/962 598, mean 29.33, middle half 24–35; real χ²(7) = 4.9 Baloto, 4.3 Revancha (critical 14.1); lag-1 correlation 0.023 (p = 0.48) and 0.060 (p = 0.06); walk-forward 592 draws × 300 tickets per rule, six amplitude rules between 0.5771 and 0.5859 matches per ticket against 0.5814, all within ±1.1 z. Tickets and draws of a given amplitude come in the same proportion, so every quintet stays at 1/962 598 (rule 5). `profile` already had the mean (`spread`, +0.29 σ). |
| Bayesian conjugate (Dirichlet posterior, simultaneous credible intervals) | a ball whose rate excludes 1/16 | TESTED `superball`: all 16 intervals cover 1/16 after `SIMULTANEOUS_Z` |
| Multiple-comparison control (Holm, Bonferroni) | false positives from scanning 43×19 features | TESTED `profile`: 38 comparisons, none survive |
| Walk-forward / holdout validation | overfitting of any rule | ENTERED: the discipline every tournament uses |
| Sequential analysis (Wald SPRT) | deciding "persist" without peeking | TESTED as a *plan*: H0 18.75 % vs H1 21 %, α=β=5 % needs ≈1 850 draws (~12 years at 156/yr) to decide. Live hypotheses will not resolve in a season; say so. |
| Extreme-value / scan statistics | a window where one ball ran hot | TESTED `physical`: max 3.61σ over 110 596 cells vs 5.11σ critical; Súper 10/14 at p=0.078 corrected. **Watch item, 2026-12-13** (`experiments/trailing-scan/`): Súper Balota 10 came out 25 times in Baloto's last 200 draws against 12.5 (z = 3.65); a fair pair of machines, searched over 16 balls × 8 trailing windows × 2 machines, shows a run that hot in 14.1 % of histories, and Revancha shows the same ball 8 times in its last 200. Not evidence. Telling 12.5 % from 6.25 % takes about 145 further Baloto draws; a fair machine predicts the run dissolves (≈ 9 appearances in those 145, not 18). It was the tie-break of the first ticket the owner asked for by judgment alone, rules set aside (04 05 08 25 32 + 10 for 2026-12-14, replaced the same evening by 14 27 33 36 42 + 13 because the routine ticket already carried the 10; `experiments/judgment/`) — a ledger entry of its own, not a change to `super`. |
| Power analysis | what size of bias the data could even see | TESTED: 80 % power only for a ball ≥2× (main) or ≥2.4× (Súper) likelier at W=200. "Clean" means "no bias ≥ +100 %", not "no bias". |
| Change-point detection (CUSUM / max-χ² over split points) | a ball set swapped mid-history | TESTED 2026-10-04: real max χ² 124 vs fair median 134, p=0.89 — no regime change |
| Bayesian online change-point detection (Adams–MacKay: a posterior over how long the current regime has lasted, hazard 1/200, Dirichlet-multinomial inside each regime) | a regime that changed recently, and a forecast rebuilt from the draws since | TESTED 2026-11-21 `online.ts`, ENTERED: it believes the current regime covers 863 of 994 Baloto draws and 951 of 994 Revancha draws, and gives 10.7 % and 3.6 % to a change within the last 50 against 22.2 % from the hazard alone — the evidence argues *against* a change. As a rule: z −0.35 (Baloto, 3 balls) and −0.35 (Revancha) against 3.12. On a planted change (ball 3 at 30 % for 400 draws, then ball 12 at 40 % for 150) it dates the change at 142 draws for a true 150 and hits 41/110 against 8/110 for the all-time count, so the null on the real draws is a finding, not blindness. |
| Self-exciting point process (Hawkes-like: P(ball\|seen in last w)) | the "persist" / hot-hand effect | TESTED 2026-10-04: ratio 1.12 (w=1), 1.04, 1.02, 1.01 (w=2,4,6) against 1.00; all inside the fair 95 % band (p 0.19–0.40) |
| Hidden Markov / regime models | latent machine states | TESTED 2026-10-04 `regime`: 2-state HMM log-lik −2687.6 vs i.i.d. −2693.3, but BIC 5602 vs 5490 — i.i.d. wins by 112 nats; the HMM predictive is ENTERED in the tournament (117/574, z=+1.00) |
| Dependence between Baloto and Revancha (same night) | shared machine quirks | TESTED 2026-10-04 `regime`: 16×16 permutation χ² = 239.6, p = 0.25; same Súper 47 vs 60.9 expected (p = 0.98) — independent |
| The leading rule's "cold" family (windows 50/100/200, recency-weighted, rank-sum ensemble, cold-and-absent), pre-registered | whether "cold" at z = +1.62 is signal or the max of 13 noises | TESTED 2026-10-06 `docs/PRERREGISTRO.md`: a uniform prior never changes the cold order (monotone in the count); the reported cell (n=3, warmup 400) is the max of a 16-cell grid; all excess sits in the middle third (z +2.40, outer thirds +0.03/+0.37); fair Monte Carlo of the rule itself gives P(z ≥ 1.62) = 0.058; cold played 11 triples, modal 6-9-15 (fixed z +1.20, rank 75/560), today's 1-4-8 ranks 535/560; six variants ENTERED (`coldFamilyRules`), all within ±1.05 against a 19-rule threshold of 3.01. Live hypothesis needs 1 767 nights. Verdict: noise. |
| Evenness of the counts (Pearson statistic of the final counts, cold and hot numbers walk-forward, repeats at lags 1–3, against 20 000 fair pairs of machines) | draws that remember: numbers that are behind catching up | TESTED 2026-12-25 (`experiments/dispersion/`), **watch item**: both machines' main numbers are more even than a fair machine usually leaves them — Pearson 23.06 (Baloto, 2.1 % of fair machines as even) and 27.73 (Revancha, 9.5 %), both together 0.8 % (27.78 and 0.9 % once one Revancha number was corrected, `experiments/official-crosscheck/`); the five least drawn of each machine matched 0.6128 a draw (z +1.96), the five most drawn 0.5402 (−2.60), against 2.97 for the main-number tournament. Found by looking, among dozens of tests. Not playable: the two machines' counts are unrelated (−0.034) and a ticket plays both draws, so the five least drawn over both matched 0.5781 against 0.5811. The Súper Balota shows nothing (26.8 %). Pairs add nothing beyond the single counts (`experiments/audit/`); the 2017 nights neither confirm nor dissolve it (1.6 % with them). |
| Pair uniformity (Genest–Lockhart–Stephens, Canada 6/49), order statistics of the sorted numbers (Coronel-Brizio, the test that rejected Mexico's Melate at p = 0.006), era splits at the two operational changes (2022-05-25 new operator, 2022-09-28 new studio) | two balls that travel together; a machine that favours low or high numbers; a change of balls or machine | TESTED 2026-12-25 (`experiments/audit/`), 20 000 fair histories: pair statistic 1 681.7 against 1 785.2 ± 70.2 (7.0 % as low) and exactly at the middle (50.8 %) once the single counts are taken out; order statistics Q 4.38 and 1.50 against 5.0 ± 3.2; the eight era cells between 6.7 % and 79 %. Nothing. The audits by ball set and by order of extraction that the UK allows cannot be run: Baloto publishes neither (at least five sets per game, tonight's chosen by a certified generator; the signed record of machines and sets exists and is not published). **2027-01-01** (`genest.py`, after the owner asked what the paper concluded — read in full that day; it found Canada's 6/49 uniform over 1 798 draws, p 0.104 to 0.479, and says it cannot see dependence between draws): the paper's Table 1 on the whole history, the program first reproducing the paper's own p-values — lack of uniformity p 0.984, 0.989, 0.922, 0.304 for one to four numbers on Baloto and 0.903, 0.692, 0.268, 0.076 on Revancha; Baloto's single numbers and pairs are as even as 2.0 % and 1.2 % of fair machines (the watch item). |
| Survivorship, Wald's question (combinations of numbers never drawn, the number × ball board, tickets built from never-hit and most-hit triples) | a blind zone of the board, or a machine that evens itself out above the level of single numbers | TESTED 2026-12-31 (`experiments/wald/`), script committed before the real run, 20 000 fair histories: never-drawn triples 2 188 against 2 222.0 ± 36.4, quadruples 113 316 against 113 275.0 ± 20.9 (2.7 %, the smallest of eleven cells against 0.45 %), board p = 0.95 and 0.49; walk-forward 630 nights, never-hit 0.5889 a draw (z +0.39), most-hit 0.5770 (−0.23), balls +0.38 and −1.25 against 2.50. A planted blind zone (draws with three numbers up to 14 drawn again half of the time) is found at z −3.25 and −4.20. Null. |
| Patterns in the drawn combinations (six shapes against their exact law, the typical class, principal components, association mining, distances inside a draw, carry-over with neighbours, twin draws, latent classes; two blind hunters scored on hidden draws) | a group of numbers that travel together, a kind of combination the machine prefers, draws of different kinds, anything two fresh readers would notice | TESTED 2027-01-01 (`experiments/patterns/`), battery committed before the real run, 5 000 fair histories: 33 cells, none below 0.05, smallest p 0.063 (pairs of draws sharing four numbers 481 against 441.1 ± 21.1); largest eigenvalue 1.294 against 1.281 ± 0.014; most drawn pair 40 against 40.3 ± 2.1; two kinds of draw gain 10.6 nats against 8.2 ± 3.0. A planted club of six numbers (two or more of them in 23.9 % of draws instead of 13.6 %) is found 20 times in 20; at 19.0 %, twice. Two blind hunters (about 235 and 350 statistics on the draws to 2024-11-30) handed in ten claims: on the 600 hidden draws the largest \|z\| is 1.16 and three of ten fall on the claimed side; their pickers showed the ball on 61 and 63 nights against 70.3. Null. |
| The 2017 nights as a holdout (the game began 2017-04-22; the dataset starts 2018-01-03, so 73 Baloto and 18 Revancha nights had never been read) | a lasting preference of a machine: let 2018–2026 "predict" 2017 | TESTED 2026-12-25 (`experiments/holdout-2017/`), six tests written before any figure was computed: the two most drawn balls of each machine came out 18 times in 91 draws against 11.4 (z +2.10, the only one that leans; family threshold 2.64; mean rank +0.81; their rate in 2017, 17.8 % and 27.8 %, is above their own selected rate of 15.1 % and 14.3 % in 2018–2026, so the excess is luck on any reading); five most drawn numbers −0.60, five least drawn +0.94, correlation of the counts −0.09 (fair ± 0.15); Súper Balota 10 came out 5 times against 4.6; Baloto's lag-2 shortage is 0.6197 there against 0.5814. The nights were merged into the dataset afterwards, the same day, at the owner's request (`rules.ts`, `FORMAT_START_DATE`). |

### Information theory & algorithmic randomness
| Area | What it would catch | Status |
| --- | --- | --- |
| Compressibility (gzip as a Kolmogorov proxy) | any regularity a universal coder can exploit | TESTED 2026-10-04: Súper 529 bytes vs fair median 530 (P=0.38); main numbers 3 386 vs 3 380 — real is *less* compressible than 98.7 % of fair histories |
| Entropy rate / conditional entropy H(Xₜ\|Xₜ₋₁) | first-order memory | TESTED 2026-10-04: 3.806 bits vs fair median 3.809 (max 4.0), P=0.42 — no memory |
| Universal prediction (context-tree weighting, Willems–Shtarkov–Tjalkens: a Bayesian mixture over every variable-order Markov model to depth 2, updated one ball at a time) | memory of any finite order — "13 follows 4", "after two 7s a 2" — without naming it in advance | TESTED 2026-11-21 `online.ts`, ENTERED: it codes the 994 Baloto Súper Balotas in 4 023 bits and Revancha's in 4 024, against 3 976 for a coder that simply knows the sixteen are equally likely — learning cost 47 bits and bought nothing. Posterior weight on "no memory at all": 100.0 % on both machines (prior 50 %). It therefore plays the most frequent balls, 11-13, every night: the best learner theory offers reproduces the posterior order, which is why the balls repeated. z −0.16 (2 balls) and +0.80 (3) on Baloto, −0.16 and −0.35 on Revancha. On planted second-order memory it hits 48 % with one ball (z = +38.8). |
| NIST SP 800-22 battery (monobit, block frequency, runs, longest run, serial, approximate entropy) on exactly fair bit streams (the four bits of the ball; the quintet's rank through Elias extraction) | PRNG-style defects | TESTED 2026-12-25 (`experiments/challenge/submissions/I/`, design nights 1–859): 91 p-values, 5 below 0.05 against 4.55 expected, smallest 0.019 against 0.00055. The runs test on the main numbers leaned the same way on both machines (z +2.35, +2.24: too many alternations) and did not repeat out of sample: −0.51 and −0.51 on the 150 hidden nights, −0.50 and −1.11 on 2017. |
| Universal predictors beyond CTW (PPM-C, LZ78, deeper context trees) and lagged mutual information (lags 1–8, within and across machines) | memory a fixed-depth model misses; dependence at a distance | TESTED 2026-12-25 (same directory): 120 walk-forward cells, largest \|z\| 2.73 (LZ78, *worse* than chance), no coder shorter than the one that knows the balls are equally likely; 192 mutual-information tests, smallest p 0.0038 against 0.00026. Null. |
| Benford / digit laws | human-generated or tampered sequences | N/A: uniform discrete 1..43 does not follow Benford by construction; a "deviation" would be an artefact |

Two independent hints point the same way — the main numbers are slightly
*too* uniform (Pearson percentile 2.9 %, compressibility percentile 98.7 %).
A third hint of the same flavour sits on the other machine: Revancha showed
all 43 numbers within its first 20 draws of 2018 (p ≈ 0.004), which is what
the old `due-numbers` statistic was really reading. Measured head-on on
2026-12-25 against 20 000 fair pairs of machines (`experiments/dispersion/`,
row above): fewer than 1 % of fair pairs are as even, the strongest single
figure in the study and still short of any corrected threshold.
That is a watch item, not a lever: over-uniformity cannot be bet on — each
machine's cold numbers did well on that machine only, a ticket plays both
draws, and it does not reach the Súper Balota.

### Time series & signal processing
| Area | What it would catch | Status |
| --- | --- | --- |
| Periodogram + Fisher's g | a ball on a cycle | TESTED `algorithms`: no significant cycle at the Bonferroni threshold (sharpest ball 33, exact Fisher p=0.027 vs 0.0012) |
| Wavelets / time-localised spectra (short-time Fourier and Morlet wavelet over the 118 indicator series of both machines, linear chirps, Lomb–Scargle in calendar time) | a cycle that exists only for a while, or drifts | TESTED 2026-12-25 (`experiments/challenge/submissions/T/`, design nights, 1 000 fair machines on the same dates): short-time Fourier maximum 23.5 against a fair median of 20.4 (p = 0.19), wavelet maximum 15.1 against 17.2 (p = 0.99), chirps p = 0.94, calendar periods p = 0.46 and 0.42. Smallest of 30 headline p-values 0.025. Its frozen spectral predictor scored at chance on the hidden nights (blind challenge below). |
| Sum series (sum, odd count, spread of each draw: autocorrelation, Ljung–Box, spectrum — the method of a Korean lottery study) | a draw's shape predicting the next | TESTED 2026-12-25 (same directory): strongest autocorrelation r = −0.113 (Revancha odd count, lag 13, corrected p = 0.15), largest Ljung–Box Q(20) 37.9 (p = 0.105), strongest period 2.63 draws (p = 0.67). Null. |
| ARIMA / state-space on counts | autocorrelated frequencies | N/A for i.i.d. categorical draws: autocorrelation of the indicator series is what `stats` and the entropy test measure, and it is nil |
| Recurrence plots / permutation entropy | deterministic structure in an apparently random series | TESTED 2026-12-25 (`experiments/challenge/submissions/I/`): permutation entropy, 18 tests, every \|z\| ≤ 1.24 (smallest p 0.064); recurrence rate and determinism, 12 tests, smallest p 0.17. Null, as expected. |

### Machine learning
| Area | What it would catch | Status |
| --- | --- | --- |
| Logistic regression on lag features | any linear-in-features memory | TESTED `algorithms`: IRLS MLE, every coefficient within one standard error of zero (gap 0.09±0.16, f200 −0.03±0.09, last 0.05±0.05); main z=−1.00, Súper z=−1.35 |
| k-NN, Markov transitions, pairwise affinity, delta system, ensemble | pattern recall | TESTED `algorithms`: all inside ±1.7 z over 673 draws |
| Gradient boosting / random forests (LightGBM 4.7, scikit-learn RF, run through MLArena 0.6.0 in a Python sidecar) | non-linear memory in the lag features (gap, frequency over 10/50/200, in-last-draw) | TESTED 2026-10-11, not ENTERED (`experiments/gbm/`). Walk-forward over draws 400–976 (577, the `super` window), one-vs-rest per ball, refit every 25 draws on past rows only, top-N distinct balls. Súper (3 balls, 108.19 expected): LightGBM 105 (z −0.34), RF 104 (−0.45), LightGBM re-tuned by Optuna on past draws only 101 (−0.77). Main (top-5 ticket, 335.47 matches expected): 345 (+0.58), 319 (−1.01), 355 (+1.19, but −0.46 at 10 trials instead of 30). Nothing nears 3.11 (27 Súper rules) or 2.97 (17 main). Within-draw AUC 0.474–0.498; log loss worse than a constant 1/16 or 5/43 in every case; learned signs flip between refits. MLArena's own shuffled 5-fold CV reported Súper AUC 0.517–0.527 against 0.475–0.480 walk-forward — the max of 30–142 trials (a simulated fair history scored 0.526). Leak audit (future perturbation, 45 843 rows rebuilt) and an independent recount reproduce. Verdict: noise, as the IRLS logistic predicted. MLArena rejected as a dependency or harness: binary-only, `tune` hard-wired to shuffled K-fold, F-beta threshold and Cook's-D tools wrong for a top-N exchangeable problem. |
| LSTM / sequence models (LSTM, GRU, 2-layer Transformer; PyTorch 2.14) | non-linear memory over the raw sequence | TESTED 2026-10-17, not ENTERED (`experiments/sequence/`). Input the last 20 draws (16-hot Súper + 43-hot mains), hidden 32, refit every 25 draws on past windows only, top-3 softmax, 579 draws per machine against 108.56 expected. Baloto: LSTM 108 (z −0.06), GRU 104 (−0.49), Transformer 105 (−0.38). Revancha as replication: 115 (+0.69), 118 (+1.00), 93 (−1.66). Log loss 2.84–3.38 against ln 16 = 2.773 for the constant 1/16 in every case — they fit noise, the Transformer most. Nothing nears 3.08 (24 Súper rules). Verdict: noise, as predicted. |
| Off-the-shelf AI lottery predictor (`cpeoples/powerpredict`: statistics, Markov, patterns, Transformer + LSTM/GRU, master ensemble) | whatever the most complete public GitHub predictor finds | TESTED 2026-10-19, not ENTERED (`experiments/powerpredict/`): its code unchanged, walk-forward, 580 draws per machine, 3 distinct balls. Súper z from −1.14 to +0.66 across six models and two machines; deep learning −0.61 / +0.66, master ensemble +0.45 / −1.14. A different random stream moved one model from +1.84 to +0.56. Its master ensemble averages ball labels. Verdict: noise. |
| Genetic algorithm fitting a seeded generator to past draws (`gnh1201/lotto_genetic_algorithm`: four integers in a Mersenne Twister seed formula, searched by `geneticalgorithm2` to reproduce the last 100 draws; plus its `test_showns` absent-numbers rule) | a pseudo-random seed behind the draws | TESTED 2026-12-20, not ENTERED (`experiments/genetic/`): its generator, scoring and GA parameters unchanged and checked value for value against the clone, adapted to 5 of 43 + 1 of 16, walk-forward on 607 draws per machine (100-draw window, refit every draw). In sample it reaches 2.03 points a draw against 0.34 by chance (0.70 matches against 0.58, Súper 8.7 %) — and 2.07 on a fair random history of the same length: selection among ~25 000 vectors, not learning. Next draw: Súper 39/607 (z +0.18) on Baloto and 46/607 (+1.35) on Revancha against 37.9; mains +0.18 / +1.14; three or more matches 9 and 8 against 7.9. `test_showns`: Súper −0.32 / +1.69, mains −0.17 / −1.54. The best vector changed on all 606 consecutive nights. The original never draws 45 and hangs when b = 0. Air machines have no seed to recover. Verdict: noise. |
| Automated rule search (161 past-only features per ball and 163 per number, every column alone, 10 000 random sparse combinations, a (50+200) evolutionary strategy for 25 generations; 40 648 distinct rules) | any rule a person would not think of — and whether a rule's record on one stretch says anything about the next | TESTED 2026-12-25, not ENTERED (`experiments/challenge/submissions/E/`), recipe written before the first run: skill on nights 401–700 against skill on 701–859 correlates −0.13 over the four cells (fair 0 ± 0.10, because the rules share columns; with a planted effect +0.85); the same rule on Baloto against Revancha −0.17 and −0.29 (fair 0 ± 0.2). The evolutionary winner reaches z ≈ 6 on discovery — and 6.4 ± 0.5 on a fair machine — then −1.08, +0.37, +0.24, −2.01 on confirmation. Best single rule z 4.02 on 459 nights; a fair machine's best reaches that in 5 % of histories. Its frozen ensemble of the top 1 % scored at chance on the hidden nights (blind challenge below). Selection, not learning. |
| Pretrained foundation models, with no training on these draws (Chronos-Bolt tiny and small on the 0/1 and rolling-count series, TabPFN v2 on eight lag features, distilgpt2 reading the draws in context, their rank average) | structure a general-purpose forecaster recognises — trend, cycle, burst, hazard — without the overfitting of a model trained here | TESTED 2026-12-25, not ENTERED (`experiments/challenge/submissions/N/`), seven candidates and the selection rule fixed before any figure was read: every model's log loss is worse than the constant (balls: TabPFN 2.7755, Chronos 2.95–4.48, distilgpt2 4.15, against ln 16 = 2.7726); Chronos fed a 0/1 series re-derives the "hot" rule (ρ = +0.73 with the all-time rate); all seven changed sign between nights 401–700 and 701–859; largest \|z\| of 28 pooled cells over 918 draws +1.66 against 3.12. The selected one (distilgpt2) scored at chance on the hidden nights. TabPFN v2.5 and later are licence-gated and were not run; Chronos-2 and TimesFM were not run (the same kind of model). |
| Conformal prediction | honest uncertainty sets around any predictor | N/A as a *predictor*; useful only as a wrapper, and the exact sets here are already known (N/16, 7 221/962 598) |

### Combinatorics & design theory
| Area | What it would catch | Status |
| --- | --- | --- |
| Exact hypergeometric enumeration | the true odds of every event | TESTED `rules`: 15 401 568 tickets, 1-in-14 overall, 7 221/962 598 for ≥3 matches |
| Mutual exclusivity / disjoint tickets | the best P(win anything) for N tickets | TESTED and ADOPTED (rule 5): 20.58 % with 3 disjoint tickets, exact optimum |
| Minimal-overlap (linear) designs for N > 8 tickets | the best P(≥3 main) once disjoint tickets are impossible (5N > 43) | TESTED 2026-10-04 `coverage.ts`: exact enumeration of the 962 598 draws (`winAnythingExact`, `countWinningDraws`); two tickets sharing one number lose 36 draws, sharing two lose 351, so the best designs share ≤ 1 and \|∪Tᵢ\| = 7 221·N − 36·Σₓ C(dₓ,2) with balanced degrees (`linearBoundDraws`). Proven optimal for N ≤ 9 (N=9: 64 917/962 598); for 10 ≤ N ≤ 20 `optimiseCoverage` reaches that bound every time and 20 000-move exhaustive searches never beat it — "linear-optimal", global optimum conjectured. P(SB) = 1 from N = 16 with balanced distinct balls, so P(win anything) = 1 whatever the main numbers. |
| Covering designs / "lottery wheels" C(v,k,t) | a *guaranteed* t-match | N/A at any sane budget: the Schönheim bound for C(43,5,3) is ⌈43/5·⌈42/4·⌈41/3⌉⌉⌉ = **1 265 tickets** to guarantee one 3-match (the La Jolla repository stops at v ≤ 32). A 2-if-5 guarantee needs ≥95 tickets and 2 matches pay nothing without the Súper Balota. Wheels redistribute wins across tickets; they do not change expected matches. |
| Group testing / orthogonal arrays | structured coverage of the 16 Súper Balotas | N/A: with 16 outcomes and one ball per ticket the optimal design is trivial — distinct balls, N/16 |
| Concentrating a budget on one night against spreading it over several | more chance of at least one hit for the same tickets | TESTED 2026-12-25 (arithmetic from rule 2): three tickets with distinct balls on one night hit at least once with 18.75 %, one ticket on each of three nights with 1 − (15/16)³ = 17.60 %; two with Revancha on one night 23.44 %, one with Revancha on two nights 22.75 %. The expected number of hits is the same either way (one per $72.000 staked with Revancha, one per $96.000 without, however it is split): distinct balls on one night turn would-be double hits into single ones. What the owner plays, two tickets with Revancha on the same night, is already the concentrated form. |
| Revancha as a second independent draw | more draws per ticket instead of more tickets per draw | TESTED and ADOPTED (rule 6) 2026-10-04: 1 − (1 − N/16)² exact, Monte Carlo agrees within 1.7σ; two Revancha tickets 23.44 % vs three plain 18.75 % at $18.000; edge n(8 − n)/256, crossover at eight tickets |

### Physics & dynamics
| Area | What it would catch | Status |
| --- | --- | --- |
| Chaos / Lyapunov exponents | whether the chamber is predictable from initial conditions | TESTED `chaos`: λ≈54 s⁻¹, error doubles every 13 ms, prediction dead in <1.5 s even at Planck precision |
| Simulated air machine (`experiments/balotera/`: two air machines following the Acuerdo 03 de 2026 protocol; ball size, machine size, air and timings assumed — the regulation does not publish them) | what would have to be physically true for a selection rule to exist | TESTED 2026-11-16, 38 000 simulated draws. Fair machine: with 0.5 s of mixing the starting slot matters (slot χ² 360 against 38, first ball from the two bottom rows 45.3 % against 32.6 %); from 2.5 s it does not (p = 0.89, and 0.68 at 8 s). A rule built on 8 000 fair draws fails on the next 8 000: hottest number 1 002 then 886, hot five 0.5769 matches a draw (z −0.59), correlation −0.105; the same split on the real history gives −0.212 (Baloto) and −0.274 (Revancha), hot five z −0.16 and −1.08. One ball 5–10 % lighter: 12.37 % against 11.63 % (z +2.31, 10 000 draws; nothing against the same-seed baseline); 10 % heavier 11.16 % (z −1.03). An effect that size needs ≈ 28 000 real draws to show, 705 000 with five ball sets rotating. The model's effect size is not calibrated; the real history is the judge and it is flat. A simulator returns what was put into it: no selection criterion. |
| Ball mass / dimension asymmetry | a light or heavy ball | TESTED indirectly via `physical`. Literature note: controlled experiments find a 1–5 % *lighter* ball biases a drum while a heavier one does not — so a real defect would show as one ball *over*-drawn, which is exactly what the windowed scan looks for and has not found |
| Schedule and mechanism (weekday, day of month, draw number modulo small periods, what the twin machine drew the night before, mixtures of ball sets, drift) | a machine, a ball set or a crew that behaves differently on some nights | TESTED 2026-12-25, not ENTERED (`experiments/challenge/submissions/M/`): 143 tests on the design nights, smallest p 0.004 against 0.00035. The strongest, "Baloto avoids the numbers Revancha drew the night before" (overlap 0.514 against 0.581, z −2.90; the reverse direction +0.81), went into its frozen predictor, which then scored the best of the blind challenge on the hidden nights (five-number matches z +2.84 against a threshold of 3.02, mean rank of the numbers +0.13) after −1.63 on the 918 draws before them: 0.5813 a draw over all 1 218 against 0.5814 by chance. Noise. |
| Ball sets and machines (the audit the UK allows: each draw's set and machine are public there) | one defective set among several | N/A with what is published: the regulation (Acuerdo 03 de 2021, Resolución 20231200009644) requires at least five ball sets per game, tonight's chosen by a certified generator, sets certified for weight, size and texture and retired on the maker's schedule; a defect in one set reaches a bettor at one fifth strength and cannot be known when buying. The signed record of the machines and sets used each night exists and is not published — only the owner could ask Coljuegos or Bogotá's Secretaría de Gobierno for it, and it would be a diagnostic, not a lever (`experiments/challenge/submissions/R/REPORT.md`). A new concession starts 2027-05-25: treat that date as a regime boundary. |
| Weather / humidity / venue | environmental drift | OPEN and almost certainly N/A: no covariate is published per draw; a proxy (month) is already a `profile` feature and is flat |

### Decision theory & game theory
| Area | What it would catch | Status |
| --- | --- | --- |
| Bayes action under a pure hit loss | which ball to order first | ADOPTED (rule 4) and declared a tiebreak |
| Minority game / crowd avoidance | sharing fewer prizes | TESTED `bias`, `pick`, `realized` (+6.9 % realised, out of sample) — a **payout** tool, excluded from `super` by the owner |
| Kelly criterion / bankroll | how much to stake | N/A for a negative-expectation bet: Kelly fraction is ≤ 0 below the breakeven jackpot; this is budgeting, not prediction |
| Optimal stopping | *when* to play | TESTED `ev` / `forecast` (jackpot threshold, Mondays) — payout side, see `docs/ESTRATEGIA.md` |
| Meta-rules / online model selection (follow the leader, exponential-weights average, contrarian, recency ensemble) | a base rule whose *record* predicts its next hit | TESTED 2026-10-06 `meta.ts`, ENTERED in the `super` tournament: all five inside noise (best +2.26 vs 2.99 over 18 rules). On a fair machine every base rule hits each draw at n/16 regardless of its record, so a selector among them covers n distinct balls and hits at exactly n/16 too: it can only inherit skill, never create it. The leader on the real history (standard base) was "persist" 347 draws and "hot" 228, switching nine times — a random walk being chased. |
| Tracking the best expert (fixed share, Herbster–Warmuth: exponential weights that keep a floor under every rule, so the forecaster can follow a *sequence* of leaders instead of the best one overall) | a rule that is good for a season and then stops — which follow-the-leader and the Bayesian average are too slow to drop | TESTED 2026-11-21 `meta.ts` (`trackingSuperRules`, η = 0.5, share 1/50, fixed in advance), ENTERED: Baloto 120/594 (z = +0.91) with 3 balls and 87/594 (+1.58) with 2; Revancha 102 (−0.99) and 59 (−1.89). Same algorithm, opposite signs on twin machines: noise. Over 60 fair histories its z averages +0.14 with sd 1. In the tests, with two one-note experts whose turn changes, it follows the switch that the Bayesian average sleeps through. Its weight on 2026-11-21: "repeat the last drawn" 19 %, "cold" 11 %, "hot-100" 10 % — nobody in charge. Used since 2026-11-21 as the order of the balls handed to the owner (rule 4), because it changes almost every night; that is variety, not skill. |
| Thompson sampling / bandits (draw one plausible machine from the Dirichlet posterior, play its best balls) | nothing by itself — it is how a learner keeps exploring while evidence is thin | TESTED 2026-11-21 `online.ts`, ENTERED: z −0.78 / −1.27 (Baloto, 3 / 2 balls), +0.17 / +0.22 (Revancha). The sixteen arms pay the same, so exploring and exploiting coincide. Its balls change every night by construction (16 of the last 16). |

### The blind challenge of 2026-12-25

On 2026-12-24 the owner gave free rein ("experimenta, haz test, imagina
soluciones diferentes… investiga repos que puedan mejorar"). So that the
search could not reward itself, it was run blind (`experiments/challenge/`):
five research agents, one line each, saw only nights 1–859 and each handed
back a frozen predictor ranking the sixteen balls and the 43 numbers;
`score.py` then ran it on nights 860–1 009 (2026-01-10 to 2026-12-23, 300
draws), giving it only the past. Threshold fixed in advance for five
submissions × four pooled measures: |z| > 3.02 (z positive = better than
chance).

| Line | Ball in the first two (37.5 expected) | Mean rank of the ball | Five-number matches a draw (0.5814) | Mean rank of the numbers |
| --- | --- | --- | --- | --- |
| M — mechanism and schedule | 48 (+1.83) | +2.19 | 0.6933 (+2.84) | +0.13 |
| T — time and frequency | 30 (−1.31) | −0.33 | 0.6067 (+0.64) | −0.21 |
| I — information theory | 40 (+0.44) | −0.33 | 0.5533 (−0.71) | +0.19 |
| E — automated rule search | 40 (+0.44) | +0.29 | 0.5600 (−0.54) | −1.27 |
| N — pretrained models | 46 (+1.48) | +0.35 | 0.5667 (−0.37) | −0.57 |

Nothing clears. M's +2.84 follows −1.63 on the 918 draws before the lockbox
with the same program (0.5813 a draw over all 1 218), and the largest of
twenty cells reaches 2.84 in about one fair challenge in twelve. Controls on
the same nights: each machine's most drawn first −3.08 on the five-number
measure (the evenness watch item, seen from the other side), a random order
within ±1.7, and a planted bias (ball 7 at 15 %) found at +3.58 and +4.28.
Power: 300 draws can only show a rule about 40 % better than chance. The
predictors stay frozen and `score.py` takes a starting night, so any of them
can be scored on later draws; a rule still goes through the tournament before
it changes a recommendation.

A sixth agent surveyed the outside world (`submissions/R/REPORT.md`). What it
changed here: the game began on 2017-04-22, not 2018 (→ `experiments/holdout-2017/`);
baloto.com has a paginated history from draw 2081 (→ `experiments/official-crosscheck/`,
one wrong number found and corrected); two audit tests the registry lacked
(→ `experiments/audit/`). What it found elsewhere: every 2025–26 repository
with an honest test against chance ends at chance (Lebanese, Vietnamese,
Spanish, UK, Thai and Singapore lotteries); no lottery work with TimesFM,
Chronos or TabPFN and such a test existed before this one.

### What this registry means operationally
1. Prediction of *which* numbers: twenty-eight Súper rules (thirteen base,
   six of the cold family, five meta, four online learners), fourteen
   main-number strategies, six information-theoretic
   tests, and five frozen predictors from independent research lines scored
   blind on a year of draws they never saw say the same thing. The
   working hypothesis is exchangeability, and the burden of proof is on any
   new technique, in a tournament, at the Bonferroni threshold.
2. The only exact levers are coverage (rule 2) and disjointness (rule 5).
3. OPEN items are invitations, with the expected result stated in advance so
   that a "finding" has to beat a prediction, not a blank page. As of
   2026-12-25 what remains open is weather and venue (no data is published),
   the audit by ball set (the records exist; only the owner can ask for them)
   and a source for Revancha's draws of April–October 2017, which the archive
   lacks.

## Scoring discipline (all Baloto models)

Every live draw is scored against what the model said before it. Update the
dataset first, score, then change the model **only** if a walk-forward or
holdout improvement exists — "afinar cuando el error lo exige, y no tocar
cuando el examen sale limpio." Never refit on a single draw.

The live half of that discipline is the **ledger** (`src/baloto/ledger.ts`,
`~/.bancolombia/baloto-ledger.json`): `baloto super --record` writes the
tickets against the next draw date *before* the draw, with their cost and
whether they play Revancha (`baloto record` does the same for tickets that
did not come from the model, under their own label); `baloto score` matches every entry to every draw
it played and reports Súper Balota hits against the exact expectation
(Σ over nights of N/16, or 1 − (1 − N/16)² with Revancha) with a two-sided
exact binomial p-value, pesos staked per hit against the model's own figure,
the current drought with its probability under the model, and the sample size
a verdict would need (`nightsToDistinguish`: 18.75 % vs 25 % takes 327
nights). Record every recommendation handed to the owner. Never score from
memory, and never backfill an entry that was not stated before its draw. The
ledger never changes a model; the tournament does.

The ledger lives outside the repo, and a container reset wipes it (this
happened on 2026-10-19; eight entries were restored from a score table and
carry a note saying their original `recordedAt` was lost). So after every
`--record`, run `bun src/index.ts baloto ledger backup` (writes
`data/baloto-ledger.json`) and commit; on a fresh container run
`bun src/index.ts baloto ledger restore`, which adds the backup's entries
the live ledger lacks and never rewrites one it has. The committed copy is a
backup, never a place to edit entries.

The dataset has a check of its own (`experiments/official-crosscheck/`,
2026-12-25): the operator's paginated history, draws 2081–2752, agrees with it
on 1 343 of 1 344 rows, and the one difference (Revancha of 2021-06-12: a 19
the archive gives as 29) was settled by `reconcileDraws`, operator over
archive. The dataset is rebuilt from the archive on a fresh container and the
29 comes back, so after `baloto update --full` run
`bun experiments/official-crosscheck/crosscheck.ts <out.json> 1 200 --fix`.
The game began on 2017-04-22 and, since 2026-12-25, so does the dataset
(`FORMAT_START_DATE`; the owner had the 2017 nights merged after they had
served once as a holdout, `experiments/holdout-2017/`). The archive has
Baloto for every night from that date but Revancha only from 2017-11-01, so
Baloto has 55 nights Revancha lacks: pair the machines by date
(`pairNights`), never by position. `bun experiments/genetic/export.ts`
writes the nights both machines have, aligned, unless given `--all`, and
`--since 2018-01-03` gives back the history every earlier experiment was run
on.

`baloto simulate` (`src/baloto/simulate.ts`) is the coverage lever made
visible: fair-machine seasons per plan (first hit, worst drought, share of
seasons with a drought ≥ k, cost per hit) and seven ball-choice rules
replayed walk-forward on the real nights. It is a tool for reading a drought
against what the coverage level hands out, and for showing that any way of
choosing balls lands on the same rate. It predicts nothing and never changes
a recommendation; a rule that looks good there still has to clear the
tournament.

When the owner asks "¿por qué no acertaste?", run `baloto postmortem`
(`src/baloto/postmortem.ts`, default `--draws 12`) instead of reasoning from
the last few results. It separates the model's own forecast (13/16 a night;
exact binomial tails for the hit count; exact (13/16)ⁿ for the drought) from
the counterfactual over every tournament rule, and prices the hindsight: the
probability that the *best* of the rules reaches the observed maximum on a
fair machine, by Monte Carlo over the maximum of correlated binomials (plays
held fixed, outcomes redrawn). On 2026-10-06, over the 12 draws since the
model went live: 2 hits against 2.25 expected (P(≤ 2) = 60 %), a 10-night
drought at 12.5 %, best rule in hindsight 5/12 while the best of 13 reaches
≥ 5 in 44 % of fair windows, no rule past |z| 2.89 on 575 draws. A window
never changes a recommendation; the full tournament column in the same table
is the only thing that can.
