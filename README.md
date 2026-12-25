# bancolombia-cli

A command-line tool **and** [Model Context Protocol](https://modelcontextprotocol.io)
(MCP) server for your Bancolombia accounts. Log in once, add the MCP server to
Claude Desktop, and Claude can read your accounts, balances and transactions in
real time — acting as a full financial advisor over **your own** banking data.

> ⚠️ **Personal use, your own account.** This tool automates access to your own
> Bancolombia account using your own credentials, the same way you would log in
> yourself. It never stores your password, and it sends your data only to the
> local Claude client you configure. Review Bancolombia's terms of service and
> use responsibly.

---

## The flow with Claude Desktop

1. **Install and log in**

   ```bash
   bun add -g @hectirry/bancolombia-cli   # or: git clone … && bun install && bun link
   bancolombia login                       # opens the portal; log in + OTP once
   ```

2. **Add the MCP server to Claude Desktop**

   Edit `claude_desktop_config.json` (see paths below) and add:

   ```json
   {
     "mcpServers": {
       "bancolombia": {
         "command": "bun",
         "args": ["run", "/absolute/path/to/bancolombia-cli/src/mcp/index.ts"]
       }
     }
   }
   ```

   Then restart Claude Desktop.

3. **Ask Claude about your money**

   Claude now has six tools (`login`, `logout`, `get_accounts`, `get_balance`,
   `get_transactions`, `session_info`) and queries your accounts live:

   > *"How much did I spend on food last month across all my accounts, and what's
   > my current net worth?"*

---

## Installation

Requires [Bun](https://bun.sh) ≥ 1.1.

The package is published as **`@hectirry/bancolombia-cli`** (public), exposing a
single `bancolombia` binary.

```bash
# Global install (once published to npm)
bun add -g @hectirry/bancolombia-cli

# …or from source
git clone https://github.com/hectirry/bancolombiacli.git
cd bancolombiacli
bun install
bun link          # exposes the `bancolombia` command globally
```

Working from a clone without linking? Every command below also runs directly via
`bun run src/index.ts <command>` — for example `bun run src/index.ts accounts`.
Throughout this README, `bancolombia <command>` and `bun run src/index.ts
<command>` are interchangeable.

The `postinstall` step downloads the Chromium build Playwright needs for browser
login. If you only use headless `connect` mode, you can skip it.

## Authentication

Two ways to establish a session — both act on your own account:

| Mode | Command | When to use |
|------|---------|-------------|
| **Browser** | `bancolombia login` | Desktop / first login. Opens the **real** portal; you log in and open your accounts yourself. Cookies + the real data endpoints are captured for reuse. |
| **Headless** | `bancolombia connect <username> <pin> [api-url]` | Servers / CI against an API proxy that speaks the `connect` contract. Exchanges credentials for a bearer token. |

### How browser login learns the real endpoints

Bancolombia's internal portal API is undocumented and changes over time, so this
tool does **not** ship guessed URLs or form selectors. Instead, `bancolombia
login`:

1. Opens the real Sucursal Virtual Personas portal in a visible browser.
2. You log in with your own credentials + OTP and open your accounts / movements.
3. While you browse, the tool records the JSON API calls your session makes and
   saves the discovered endpoints to `~/.bancolombia/endpoints.json` (raw samples
   go to `captures.json` for debugging).
4. Later, `accounts` / `transactions` (and the MCP tools) replay those endpoints
   using your saved cookies, normalising the responses to a common shape.

Your credentials are typed only into the real site — the tool never sees or
stores them, only the resulting cookies and endpoint URLs.

Your session is stored under `~/.bancolombia/` with `0600` permissions.
**Credentials themselves are never written to disk** — only the resulting cookie
storage-state (browser mode) or bearer token (headless mode).

Run `bancolombia logout` to erase everything.

## CLI commands

```
bancolombia login                                   Interactive browser login
bancolombia connect <user> <pin> [api-url]          Headless login via API proxy
bancolombia accounts                                List accounts + net worth
bancolombia balance [accountId]                     Quick balance(s)
bancolombia transactions <accountId> <from> <to>    Full transaction history (YYYY-MM-DD)
bancolombia whoami                                  Show the current session
bancolombia captures                                Show endpoints/data discovered at login
bancolombia logout                                  Clear the session
bancolombia server [--port 3200]                    Start the local REST API
bancolombia mcp                                     Start the MCP server (stdio)
bancolombia baloto <subcommand>                     Statistical study of Baloto
```

`transactions` fetches the **complete** history for the date range, not just the
first page — see [Transaction pagination](#transaction-pagination) below.

## Transaction pagination

`bancolombia transactions <accountId> <from> <to>` returns **every** page of
history for the range, not just the first. How it walks the pages depends on the
session mode:

- **Connect mode** — the proxy exposes an explicit page index, so the tool
  requests successive pages (`page` / `pageSize`, 100 records per page) until a
  page comes back short or empty.
- **Browser mode** — the real portal's paging contract is unknown, so the tool
  appends a best-effort page parameter to the discovered endpoint and stops as
  soon as a page yields no new transactions (deduplicated by id). This is safe
  even if the portal ignores paging entirely — a re-served first page simply adds
  nothing new and paging stops. The parameter name defaults to `page` and is
  configurable via `BANCOLOMBIA_TX_PAGE_PARAM`.

Both paths cap the number of pages fetched, so a misbehaving endpoint can never
hang the CLI.

## Session expiry

Sessions don't last forever, and the tool now fails with a clear, actionable
message instead of an opaque error when one lapses:

- **Connect mode** sessions record an `expiresAt`; once past it — or when the
  proxy rejects the saved token with `401` / `403` — commands raise
  *"Your Bancolombia session has expired … run `bancolombia connect` again"*.
- **Browser mode** sessions expire opaquely on the cookie side. Expiry is
  detected lazily: when the portal rejects the saved cookies (a `401` / `403`, or
  a redirect to the login page), the same actionable error is raised, pointing
  you at `bancolombia login`.

In both cases, re-run the matching login command to establish a fresh session.

## REST API

`bancolombia server` starts a local [Hono](https://hono.dev) API on
`http://localhost:3200`:

| Method & path | Description |
|---------------|-------------|
| `GET /health` | Liveness check |
| `GET /api/whoami` | Session info |
| `GET /api/accounts` | Accounts with balances |
| `GET /api/accounts/:id/balance` | Balance for one account |
| `GET /api/transactions?accountId=…&from=…&to=…` | Transaction history |

## MCP server

The MCP server (`src/mcp/index.ts`, or `bancolombia mcp`) speaks JSON-RPC over
stdio and exposes:

| Tool | Description |
|------|-------------|
| `login` | Headless login (username / PIN / api-url) |
| `logout` | Clear the stored session |
| `session_info` | Current session details |
| `get_accounts` | All accounts + net total by currency |
| `get_balance` | Balance for a single account |
| `get_transactions` | Transactions in a date range |

### `claude_desktop_config.json` locations

| OS | Path |
|----|------|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |
| Linux | `~/.config/Claude/claude_desktop_config.json` |

## Baloto: can statistics improve your odds?

`bancolombia baloto` answers that question with the actual draw history rather
than folklore. The short version:

| Question | Answer |
|----------|--------|
| Can past results predict future ones? | **No.** Seven independent tests over 952 draws find nothing that distinguishes Baloto from a fair random machine. |
| Is there a hidden pattern in the shape of the results? | **No.** 19 structural properties — sum, spread, clustering, carry-over, parity, primes — compared against 200 000 simulated fair draws: not one deviates, before or after correcting for multiple comparisons. |
| Do hot / cold / "due" systems work? | **No.** Backtested over 852 draws, every system lands within 1.3 σ of a random ticket. |
| Is *anything* predictable? | **Yes — the players.** Numbers 1–31 appear on tickets ~1.28× as often as 32–43, and 7 is played 1.27× as often as an average number. |
| Does that help? | **A little.** Every category is pari-mutuel, so an unpopular combination is shared with fewer winners. It raises the return per ticket by roughly 3–5 percentage points — it does not make Baloto profitable. |

```bash
bancolombia baloto update --full --verify   # download + cross-check the history
bancolombia baloto stats                    # is the machine fair?
bancolombia baloto backtest                 # do the popular systems work?
bancolombia baloto profile                  # real draws vs a simulated fair machine
bancolombia baloto pca                      # principal components + what predicts sharing
bancolombia baloto physical                 # hunt for a biased ball, and measure the power to find one
bancolombia baloto chaos                    # twin-simulate the chamber; measure how fast prediction dies
bancolombia baloto bias                     # how do players choose numbers?
bancolombia baloto ev "3,7,12,17,23+7" -j 52800000000
bancolombia baloto realized                 # selection rule backtested in actually-paid pesos
bancolombia baloto pick -n 5                # combinations the crowd avoids
bancolombia baloto super -n 3               # maximise P(hit the Súper Balota), and nothing else
bancolombia baloto algorithms               # Markov, affinity, k-NN, delta, logistic, periodogram — walk-forward
bancolombia baloto regime                   # hidden-Markov regimes vs i.i.d. by BIC; Baloto × Revancha independence
bancolombia baloto super -n 2 --revancha    # the same tickets in both of the night's draws: 1 − (1 − N/16)²
bancolombia baloto super -n 3 --record      # …and write the tickets to the ledger before the draw
bancolombia baloto record --model sim/owner-pick --ticket "05 08 24 27 36 + 15" --revancha
                                            # tickets that did not come from the model (the owner's own picks), scored under their own label
bancolombia baloto score                    # every recorded recommendation vs the draw that followed
bancolombia baloto postmortem --draws 12    # why the last draws were missed, and what chance alone would have "found"
bancolombia baloto simulate -n 2 --revancha # what each level of coverage buys over a season; the ball choice replayed on the real nights
bancolombia baloto ledger backup            # copy the live ledger into data/ (commit it); `ledger restore` brings it back
```

### The ledger: the model's word, on the record, before the draw

`baloto super --record` stores the tickets against the next draw date, with
what they cost and whether they also play Revancha; `baloto score` matches
each entry to every draw it played and reports Súper Balota hits against the
exact expectation (N/16 a night, or 1 − (1 − N/16)² with Revancha) with a
two-sided exact binomial p-value, the pesos staked per hit against what the
model implies, the current drought and how often the model itself produces
one that long, and the sample size the ledger would need before a streak
could mean anything (18.75 % vs 25 % takes 327 nights; vs 21 %, 2 425). It
exists so that scoring is never done from memory or in hindsight — and it
never refits anything; only the walk-forward tournament can change a
recommendation.

When a run of misses raises "why didn't you hit?", `baloto postmortem`
answers it in two separate columns. First the model's own forecast for the
last K draws: a miss is 13/16 a night, the hit count is an exact binomial
(2 of 12 at 3/16 has P(≤ 2) = 60 %), and a drought has an exact probability
((13/16)¹⁰ = 12.5 %). Then the counterfactual: every rule in the tournament
replayed over the same nights, with the one figure that keeps hindsight
honest — how often the *best* of those rules reaches the observed maximum on
a fair machine (Monte Carlo over the maximum of correlated binomials, the
plays held fixed and only the outcomes redrawn). On 2026-10-05 the best rule
in hindsight hit 5 of 12 against 2.25 expected; the best of thirteen rules
reaches 5 or more in 44 % of fair windows. Beside both sits the full
tournament z, which alone can change anything.

### Simulating a season: what coverage feels like

`baloto simulate` answers the question a drought raises — "is the model
broken?" — with the same discipline as everything else: a measurement. Its
first table plays N distinct Súper Balotas a night, with and without
Revancha, through 20 000 simulated seasons of 156 nights on a fair machine.
The per-night rates are exact and known (N/16, or 1 − (1 − N/16)² with
Revancha); the simulation adds what the formula does not show at a glance:
when the first hit arrives, how long the worst drought of a season runs,
and how often a drought of a given length appears. With two tickets and
Revancha (23.4 % a night) the median first hit is night 3, the worst drought
of a typical year is 14 nights, and 95 % of seasons contain a drought of ten
or more. A ten-night drought is not the model failing; it is what that
coverage level hands out every year. Four tickets with Revancha bring the
typical worst drought down to 7 and make a ten-night one a one-in-five-years
event.

Its second table replays seven ways of choosing the balls — fixed sets, the
most and least drawn so far, a seeded rotation, repeat-the-last — over the
988 real nights that have both draws, strictly walk-forward. All of them
land between 22.9 % and 25.4 % against 23.4 % expected, and every one lived
through a drought of 17 to 26 nights. The best of seven rules on a window of
100 or 12 nights is always above zero; it is read against the tournament's
Bonferroni threshold, and nothing reaches it.

### Regimes and the second machine

Two open items from the research registry, run: a two-state hidden Markov
model on the Súper Balota fits the data slightly better than i.i.d. (log-lik
−2687.6 vs −2693.3) but BIC charges it 112 nats for the privilege — there are
no regimes. And the Baloto and Revancha Súper Balotas drawn minutes apart are
independent (16×16 permutation χ² p = 0.25; same ball 47 times against 60.9
expected). The HMM's one-step predictive is in the tournament anyway, where
it scores 117/574 (z = +1.00): noise, on the record.

### "Have you tried machine learning?" — walk-forward, yes

`baloto algorithms` takes every predictor that sounds like statistics and
scores it the only honest way: each one sees nothing but the draws before the
one it bets on, over 673 real draws, against the 0.5814 matches per ticket a
blind guess earns.

| Algorithm | Matches/ticket | z | What it does |
| --- | --- | --- | --- |
| neighbours | 0.6033 | +0.79 | what followed the 25 past draws most like the last |
| markov | 0.5914 | +0.38 | numbers that most often followed the ones just drawn |
| random | 0.5864 | +0.19 | the baseline |
| delta | 0.5849 | +0.13 | replay a past gap pattern from a new start |
| affinity | 0.5706 | −0.41 | greedy set of numbers that co-occur most |
| ensemble | 0.5587 | −0.90 | majority vote of the five below/above |
| logistic | 0.5557 | −1.00 | per-ball regression on gap, recent frequency, last draw |
| periodic | 0.5394 | −1.63 | each ball's dominant cycle, projected one step ahead |

Nothing clears ±2. The logistic regression's fitted coefficients are all
within ±0.01 of zero — it learned, correctly, that none of the features carry
information. Fisher's g-test on each ball's on/off series finds no significant
cycle once the threshold is spread over 43 balls (sharpest: ball 33 at a
2.9-draw period, p = 0.011 against a 0.0012 threshold). The same two ideas were
entered in the Súper Balota tournament and landed at z = −1.22 and +1.34. If a
row ever clears ±2 on fresh data, that is news; until then they are ways of
guessing with extra steps.

### Súper Balota: six rules tried, none of them work — and one that does not need to

`baloto super` answers a narrower question than the rest of the suite: forget
payout, just hit the Súper Balota. Six selection rules were run walk-forward
over 564 draws — highest posterior, lowest posterior, avoid the last three,
repeat the last three, a fixed 1-2-3, and the least played. Every one lands
inside the noise band around the theoretical rate, best at z = +1.54 with six
comparisons on the table.

| Rule | Hits | Rate | z |
| --- | --- | --- | --- |
| lowest posterior (cold) | 120/564 | 21.3 % | +1.54 |
| highest posterior (hot) | 114/564 | 20.2 % | +0.89 |
| repeat the last three | 100/564 | 17.7 % | −0.62 |
| avoid the last three | 93/564 | 16.5 % | −1.38 |
| fixed 1-2-3 | 92/564 | 16.3 % | −1.48 |
| least played by the crowd | 92/564 | 16.3 % | −1.48 |

Three more folk systems were entered later, on 567 draws, and landed the same
way: hot over the last 100 (18.7 %, z = −0.03), most overdue (17.5 %,
z = −0.79) and Markov successors of the last ball (17.5 %, z = −0.79). The set
lives in `standardSuperRules` so that every future idea is scored against the
same bar instead of a fresh one.

Nothing predicts the ball. What *is* exact is the coverage arithmetic: N
**distinct** Súper Balotas are mutually exclusive events, so they hit with
probability N/16 — 6.25 %, 12.50 %, 18.75 % — with no assumption about the
machine at all. That is the whole lever, and it is a real tripling at three
tickets.

The same lever has a second handle. Revancha is a complete second draw the
same night (5 of 43 + 1 of 16, its own machines, independent of the first:
`regime` p = 0.25) in which the ticket's numbers play again, for $3.000 on
top of $6.000. A ticket with Revancha therefore gets two tries at its Súper
Balota, and N tickets with distinct balls hit at least once with probability
1 − (1 − N/16)²: 12.11 %, 23.44 %, 33.98 % for one, two, three
(`nightCoverage`, verified by Monte Carlo against the real prize tiers). Per
peso that beats extra tickets: $18.000 as three plain tickets hits 18.75 %
(20.58 % win anything), as two tickets with Revancha 23.44 % (25.72 %). The
advantage is exactly n(8 − n)/256 for n Revancha tickets against 1.5n plain
ones, so it holds up to seven tickets, ties at eight (75 % either way) and
reverses beyond, where sixteen distinct balls are a certainty and a second
draw never is. `baloto super` prints both routes side by side; `--revancha`
plans and records the night that way.

Since the objective cannot separate the sixteen, the order among them is a
tiebreak. The default is the Bayes action for the stated objective — highest
posterior mean first — with the report saying plainly that the gap is noise.
`--tiebreak crowd` instead prefers the least-played balls: out of sample the
hit rate is statistically identical (14.8 % vs 19.4 %, both within 2σ of
18.75 %) while the +Súper tiers pay 1.53× more per winner on 19 % fewer
co-winners. That is a payout criterion, which is why it is opt-in.

`--tiebreak tracker | ctw | changepoint | thompson` hands the order to a
learner that updates after every draw (`src/baloto/online.ts`, and
`trackingSuperRules` in `meta.ts`). They are the algorithms that the theory of
sequential prediction offers for "learn from every miss", each with a
guarantee: tracking the best rule with fixed share follows a *sequence* of
leaders; context-tree weighting is the universal predictor for memory of any
finite order; Bayesian online change-point detection keeps a posterior over
how long the current regime has lasted; Thompson sampling plays the best
balls of one machine drawn from the posterior. All four are entered in the
tournament (twenty-eight rules, |z| > 3.12) and all four are inside noise on
both machines — the tracker at +1.58 on Baloto and −1.89 on Revancha with two
balls. The tests plant memory, a change of regime and a switch of leader and
each learner finds its own, so the null on the real draws is a result: the
universal predictor ends with 100 % of its weight on "no memory at all" and
codes the history in 4 023 bits against 3 976 for a coder that simply knows
the balls are equally likely. A learner's order is therefore an order and
nothing else — the probability printed is the same N/16, and a ball the
evidence separates still comes first. What it changes is that the balls move:
the posterior order has been 11-13-7 since September, the tracker changed its
pair on 15 of the last 16 nights.

The five
main numbers are chosen by structure alone (`optimiseCoverage`), because the
Súper-Balota objective does not constrain them and every quintet is equally
likely — no popularity or shape criterion, with one exact rule: the tickets
share no main number. Two
tickets can only both reach three matches if they share numbers, so disjoint
tickets make those events exclusive and "win anything" hits its ceiling:
20.58 % with three tickets, against 20.49 % at overlap 2 and 19.36 % for three
copies of the same line (3 169 413 / 15 401 568, exact).

### The backtest that found a 19 % error: prizes are funded net of VAT

With the official allocations in hand, the money side becomes checkable: each
tier's published pool divided by its allocation is that draw's gross revenue,
and dividing by the winner-implied ticket count yields the revenue **per
ticket**. Across 695 draws that number is $4.790–4.858 before mid-2025 and
$5.072 after — which is $5.700/1,19 and $6.000/1,19. The regulation's
"ingresos brutos" is the bet net of the 19 % VAT, and the model had been
overstating every pool by that factor. Two backtests confirm the correction:

| Metric | before | after |
|---|---|---|
| Median error predicting each tier's payout per winner (2 780 tier-draws) | 18.0 % | **5.7 %** |
| Expected jackpot falls across 695 draws (14 observed) | 11.8 | **14.1** |

The corrected economics move the headline figures modestly: an unpopular
ticket returns ~68 % (was ~69–71 %), the break-even jackpot is ~$83 000 M, and
the chance the rolling jackpot crosses break-even before falling drops to
~32 %.

### The official regulation, verified at the source

The game is governed by Coljuegos acuerdos published as PDFs on baloto.com
(`static.baloto.com/static/docs/acuerdo-*.pdf`). The constants in `rules.ts`
now carry the regulation's exact values rather than press figures:

- **Prize plan** (Acuerdo 03 de 2021, art. 2.5.1): 36,744 % / 2,395 % /
  0,480 % / 0,525 % / 0,455 % / 1,485 % / 1,186 % / 6,730 % of gross sales —
  summing to exactly the 50 % return the regulation guarantees. Category 8 is
  officially "match the second-set number" with at most one main match, paying
  back the bet VAT included.
- **The jackpot grows slower than its headline share.** Of the 36,744 %
  assigned to the first category, only 34,244 % reaches the pot while the
  cumulative fall probability is under 40 %, and **32 %** once it passes 40 %
  (the regulation prescribes the same PAcum product formula this repo uses).
  The difference feeds a prize-reserve fund capped at $8.000 millones. A long
  roll-over is in the 32 % regime almost throughout — the EV model and the
  when-will-it-fall simulation use the effective rate.
- **Prices** (Acuerdo 02 de 2025, 28 April 2025): the Baloto bet rose from
  $5.700 to $6.000 and Revancha from $2.100 to **$3.000**, VAT included; the
  same acuerdo approved the additional Monday draw whose lower sales the
  dataset independently detects (~125k tickets vs ~360k on Saturdays).
- **Minimum jackpot**: $4.000 millones (art. 2.5.1, parágrafo 6).

### Where the data comes from

Two independently operated public archives are scraped. `update --verify`
cross-checks one against the other: over 1 402 comparable draws they agree on
all but three, and each of those three is a defect in the *secondary* archive
(it repeats the Baloto Súper Balota on Revancha rows through parts of
2021–2024, and swaps the two games on one 2025 date). Only draws from
2017-04-22 onwards are kept: that Saturday the current game began — before it
Baloto was a different game (six balls from 1–45) and mixing the two would
corrupt every statistic. The archive has Baloto for every night since, and
Revancha from 2017-11-01, so Baloto's history is 55 nights longer. (Until
2026-12-25 the dataset started on 2018-01-03; the 2017 nights were read once
as a holdout, `experiments/holdout-2017/`, and then merged.) The operator's
own paginated history covers draws 2081 onwards (2021-05-01) and agrees with
the dataset on 1 343 of 1 344 rows (`experiments/official-crosscheck/`).

Two artefacts are removed automatically and disclosed in the output: a result
the archive repeats one day later (Baloto is drawn Monday, Wednesday and
Saturday, so two draws are never a day apart), and prize breakdowns whose
columns do not multiply out — `prize per winner × winners = total paid` is
checked on every row, which catches a 2021 page that renders one winner of
$37 521 175 as 37 million winners.

### A calibration failure worth reading about

The first version of the preference model assumed a ticket's five slots were
independent, which makes the match count a Poisson-binomial. Fitting it to the
winner counts looked fine — the likelihood improved, the holdout validated —
and it was badly wrong in a way no in-sample score exposed. Comparing predicted
against actual winners *tier by tier* across 695 draws:

| Category | actual / predicted, before | after |
|---|---|---|
| 5 + Súper Balota | **0.052** | 0.976 |
| 4 + Súper Balota | 0.262 | 0.989 |
| 3 aciertos | 0.649 | 1.010 |
| 2 + Súper Balota | 1.014 | 1.003 |
| 1 ó 0 + Súper Balota | 1.085 | 0.998 |

Perfectly monotone, and a nineteen-fold over-prediction at the top. Independent
slots allow a ticket to hold more or fewer than five numbers, which fattens the
tail of the match distribution — exactly where the high-match categories live.
The likelihood never noticed because the eighth category holds ~20 000 winners
against ~100 in the fourth, so the fit optimised the categories that carry the
count mass and let the tail drift by a factor of nineteen.

The fix is the exact distribution: matching k of the drawn balls has probability
e_k(w_drawn)·e_{5−k}(w_rest) / e_5(w_all). Every tier now lands within 10 % of
its observed count, and the jackpot tier — 14 winners across 695 draws — is
predicted at 14.

The lesson generalises past this repo: a model can validate out of sample on the
statistic it was fitted to and still be wrong by more than an order of magnitude
on the quantity you actually care about. Checking predicted against observed
*per category*, rather than in aggregate, is what caught it.

### Looking for a pattern, properly

`baloto profile` takes 19 structural properties of a result — the sum, how
spread out the numbers are, how many share a tens-block, how many carried over
from the previous draw, parity, primes, multiples of five, gaps — and compares
each against 200 000 draws from a machine that is fair by construction. Each
property is tested twice: once on its average, once on the shape of its whole
distribution.

That is 38 comparisons, and testing 38 things and reporting the best one is
precisely how lottery "systems" get invented, so Holm's correction is applied
across all of them. The result on the real data is that **nothing deviates** —
not even before the correction. The largest discrepancy in the whole table is
1.6 σ.

The same machinery feeds `pick --typical`, which keeps only combinations whose
shape a fair machine produces routinely. That changes no probability whatsoever
— it exists because a ticket reading `39 40 41 42 43` is hard to hand over, and
a naturally-shaped alternative costs less than a percentage point of return.

### Do the balls "vibrate"? — the one folk theory that has ever worked

Physical bias is not superstition: biased roulette wheels were profitably
exploited in the 19th century, and gravity-pick lottery machines have been found
off-balance often enough that operators now rotate certified ball sets and weigh
them. `baloto physical` takes the idea seriously in two steps.

**A bias that comes and goes.** Every other test here assumes a bias constant
across all 952 draws — which would dilute a six-month problem into invisibility.
The scan instead sweeps every window of 50, 100 and 200 draws, 107 887
window-and-ball combinations, and compares the *largest* deviation found
anywhere against the largest a fair machine produces under the same search. The
real history reaches 3.61 σ; a fair machine typically reaches 4.48 σ and clears
4.93 σ one time in twenty. The draws are calmer than chance.

The hottest stretch it finds is instructive: ball 9 came up **14 times in the 50
draws** between 2025-10-20 and 2026-02-11, against 5.8 expected — a 3.61 σ
smoking gun. In the 78 draws since, it came up 9 times against 9.1 expected
(−0.02 σ). And betting the hottest ball of the previous 50 draws, every draw for
902 draws, hits 11.42 % of the time against 11.63 % expected by chance.

**How big a bias could hide here.** A clean result is worth only as much as the
test's power, so the second half simulates genuinely heavy balls:

| Ball is heavier by | Chance of noticing |
|---|---|
| +5 % | 2 % |
| +10 % | 5 % |
| +20 % | 32 % |
| +30 % | 74 % |
| +50 % | 100 % |

And the bias that would matter: five balls would each have to run **9.4 %**
heavy just to bring a ticket to break-even. That sits at about a 5 % chance of
detection — so a profitable bias genuinely cannot be ruled out with 952 draws.
It equally cannot be *located*, and a bias you cannot attribute to specific
balls is one you cannot bet on. `baloto backtest` is the direct test of trying
anyway, and it comes back at −1.26 σ.

### Simulating the machine itself — the attack that beat roulette

The most physically serious proposal is also historically credible: the balls
obey Newtonian mechanics in a controlled chamber, so simulate it. Thorp and
Shannon's wearable computer beat roulette exactly this way in 1961, and the
Eudaemons made it pay in the late 1970s.

`baloto chaos` answers with a measurement instead of an appeal to randomness.
It runs two bit-identical, fully deterministic simulations of the chamber —
43 balls, gravity, an air jet, elastic collisions — differing by **one
nanometre** in a single ball's position, and watches them diverge:

| Time | Separation between the twins |
|---|---|
| 0.0 s | 10⁻⁹ m |
| 0.2 s | 5×10⁻⁶ m |
| 0.4 s | 0.34 m |
| 0.5 s+ | fully decorrelated |

The fitted Lyapunov exponent is **λ ≈ 54 per second**: the error doubles every
13 ms (robust across perturbation sizes 10⁻¹² to 10⁻⁶ and across seeds).
Foresight ends when the amplified error fills the chamber, t = ln(L/δ)/λ, which
makes precision almost worthless — it only buys time logarithmically:

| Initial state known to… | Prediction survives |
|---|---|
| a millimetre (naked eye) | 0.11 s |
| a micron (microscope) | 0.24 s |
| an atom's width | 0.41 s |
| **the Planck length (physical limit)** | **1.46 s** |

A real draw mixes the balls for tens of seconds. This is the quantitative
difference between roulette and a lottery machine: a roulette ball undergoes a
handful of chaotic bounces (foresight of seconds is achievable and was
achieved); a lottery ball undergoes ~21 collisions per second for the whole
mixing cycle. And beyond the initial conditions, the real chamber is not even
isolated — every ball takes ~10²³ air-molecule impacts per second, injecting
fresh uncertainty far above the Planck scale continuously. The machine is not
hard to simulate; it is an entropy generator, and the mixing time is the
design parameter that makes it one. This is *why* the draws pass every
statistical test in this repo.

### Principal components, and the question they cannot answer

`baloto pca` exists partly to draw a line. PCA is unsupervised: it finds
directions of maximum variance and never sees an outcome, so it can never
identify "the variables that influence winning". What it *can* do is say
whether the draws contain latent structure at all — a hidden factor would carry
more variance than chance allows.

On the 952 × 43 matrix of which balls came out, the leading component carries
**3.30 %** of the variance against **3.39 %** for a simulated fair machine, with
a chance limit of 3.52 %. No component exceeds it. Note the comparison is
against simulated spectra rather than a flat line: in any finite sample the
first component is always the largest, which is exactly how a spurious "factor"
gets reported.

The supervised half of the same command asks a question that *does* have an
answer, because it has a real response variable: the share of winners who
matched three or more numbers. Regressed on the shape of the drawn combination
across 695 draws, it explains **35.7 %** of the variation in how crowded the
prizes are:

| Property of the drawn numbers | Effect | t | Meaning |
|---|---|---|---|
| how many are ≤ 31 | **+0.213** | 3.89 | more people share it |
| tens-blocks touched | **+0.219** | 4.63 | more people share it |
| sum | −0.386 | −7.14 | fewer people share it |
| spread | −0.224 | −5.61 | fewer people share it |
| how many are even | −0.140 | −4.63 | fewer people share it |
| biggest single-decade cluster | +0.019 | 0.45 | no effect once decades is controlled for |

That last row is a correction. An earlier specification omitted `decades` and
reported `biggest-cluster` at −0.105 (t = −3.14), which reads as "players avoid
clustered combinations". It does not survive: adding the number of tens-blocks
touched collapses it to +0.019 (t = 0.45). The real variable is how widely the
numbers are spread across the coupon, and `biggest-cluster` was proxying for it.
The qualitative reading survives — players spread their picks out, so spread-out
combinations are more crowded — but the coefficient that was quoted for it does
not.

Read the two halves together: nothing predicts *which* numbers come out;
several things predict *how many people already had them*.

### How the player-preference model works

Nobody publishes which combinations were bought, but the operator publishes
**how many tickets won each category**. That is enough. A random player's ticket
contains number *i* with probability π_i (Σπ = 5); treating the five slots as
independent would make the number of matches against a drawn combination a
Poisson-binomial — but a ticket holds *exactly* five numbers, and that
distinction turned out to matter enormously (see below). The exact distribution
under weighted sampling without replacement is a ratio of elementary symmetric
polynomials, and that is what the model uses.
Fitting π to ~700 published breakdowns recovers the crowd's preferences, and the
unknown ticket volume drops out of the likelihood — so the estimate does not
depend on guessing how many tickets were sold.

Giving all 43 balls their own parameter *overfits*: it predicts unseen draws
worse than assuming no bias at all. The model therefore estimates a handful of
interpretable effects instead ("can this be a day of the month", "is it 7", a
smooth drift from low to high), and `baloto bias` re-runs the held-out check
every time so the claim is never taken on faith.

### The selection rule, backtested in pesos that were actually paid

Every other check scores selection against a *model* of the crowd. `baloto
realized` removes the model from the scoring side: a rule is evaluated against
the numbers that really came out and the per-winner prizes really published.
The rule's aggressiveness γ is learned on the first 347 draws and validated on
348 the model never saw:

| Rule | Realised $/ticket (unseen half) |
|---|---|
| imitate the crowd (γ = −1) | $589 |
| uniform quick-pick (γ = 0) | $593 |
| lean hard against (γ = 8, learned) | **$630 (+6.9 %)** |

The value is monotone in γ on both halves, and the win rate stays flat
(6.6 % vs 7.0 %) — the odds never move; only the pesos per win do, which is
precisely the sharing mechanism's signature. The jackpot tier is excluded from
the metric: it has fallen 14 times in the whole history, so its realised value
is noise (including it flips the γ ranking between halves — noise showing
itself). The mechanism is measured where thousands of payouts exist, and it is
the same mechanism the EV model applies to the jackpot.

### What "improving your odds" can and cannot mean

Nothing changes your probability of winning: every combination is 1 in
15 401 568 for the jackpot and 1 in 14.4 for any prize. What a player controls
is *how many people share the prize when it lands*. At a $52 800 million
jackpot, a typical birthday ticket returns about 66.4 % of its price; a
combination the crowd avoids returns about 71.1 %. Both are losing bets — the
break-even jackpot is roughly $81 000 million.

## Configuration

All optional — see [`.env.example`](./.env.example). Notable variables:

| Variable | Default | Purpose |
|----------|---------|---------|
| `BANCOLOMBIA_HOME` | `~/.bancolombia` | Where the session is stored |
| `BANCOLOMBIA_API_PORT` | `3200` | Local REST API port |
| `BANCOLOMBIA_PORTAL_URL` | Bancolombia portal | Site automated by browser login |
| `BANCOLOMBIA_API_URL` | — | Default headless proxy URL |
| `BANCOLOMBIA_HEADFUL` | `false` | Show the browser window during login |
| `BANCOLOMBIA_TX_PAGE_PARAM` | `page` | Query param appended when paging browser-mode transactions |

## Architecture

```
src/
  index.ts          CLI entry (commander)
  constants.ts      Endpoints, selectors, defaults
  config.ts         Env-resolved runtime config
  http.ts           fetch wrapper (JSON, timeouts, typed errors)
  schemas/          Zod schemas (Account, Transaction, Session, …)
  services/
    session.ts      Load/save/clear session (0600)
    auth.ts         browserLogin() (Playwright) + connect() (headless)
    discovery.ts    Capture + infer real endpoints; normalise responses
    bancolombia.ts  Data access: accounts, balances, transactions, summary
  api/app.ts        Hono REST API
  mcp/index.ts      MCP server (6 tools)
  baloto/
    rules.ts        Game format, prize categories, combinatorics, tax
    source.ts       Scrapers for the two public result archives
    dataset.ts      Local history: validation, de-duplication, checksums
    update.ts       Two-pass ingestion (draws, then prize breakdowns)
    random.ts       Seeded RNG for the Monte Carlo null distributions
    stats.ts        Fairness tests against simulated fair histories
    profile.ts      Structural comparison of real draws vs a fair machine
    pca.ts          Principal components + regression on prize crowding
    physical.ts     Time-localised bias scan and detection-power curve
    chaos.ts        Deterministic chamber simulation and Lyapunov measurement
    backtest.ts     Walk-forward scoring of hot/cold/due/birthday systems
    bias.ts         Player-preference model fitted to winner counts
    ev.ts           Pari-mutuel expected value, sharing and break-even
    pick.ts         Generator for combinations the crowd avoids
    realized.ts     Selection rule backtested against real draws and payouts
  commands/         One file per CLI command
  ui/format.ts      Terminal tables & money formatting
```

## Development

```bash
bun install
bun run typecheck          # tsc --noEmit
bun test                   # unit tests (endpoint discovery + normalisers)
bun run src/index.ts --help
bun run src/mcp/index.ts   # start the MCP server directly
```

### Try it without a real account

A mock API proxy under [`examples/mock-proxy.ts`](./examples/mock-proxy.ts)
implements the same contract as the headless `connect` flow and serves realistic
fake data, so you can exercise the whole CLI / REST / MCP pipeline end-to-end:

```bash
# Terminal 1 — start the mock backend on :4599
bun run examples/mock-proxy.ts

# Terminal 2 — connect to it (any username / PIN is accepted) and query
export BANCOLOMBIA_HOME=/tmp/bancolombia-demo      # keep it out of ~/.bancolombia
bun run src/index.ts connect 1234567890 0000 http://localhost:4599
bun run src/index.ts accounts
bun run src/index.ts transactions ahorros-01 2026-07-01 2026-07-31
```

The same session is used by the MCP tools, so pointing Claude Desktop at
`bun run src/mcp/index.ts` (with the same `BANCOLOMBIA_HOME`) lets you try the
`get_accounts` / `get_transactions` tools against the mock too.

## Security notes

- Credentials are entered by you (browser) or passed once to a proxy (headless)
  and are **never persisted**. Only session tokens / cookies are stored, locally,
  with restrictive permissions.
- The MCP server exposes data only over stdio to the client you configure; it
  opens no network ports of its own.
- Treat `~/.bancolombia/` like any other secret: a stored session grants access
  to your account until you `logout` or it expires.

## License

[MIT](./LICENSE)
