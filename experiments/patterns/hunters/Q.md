No project instructions about this lottery were in my context (no CLAUDE.md or similar). The only extra material was five short background quotes from the coordinator session, which I did not treat as instructions.

**Overall verdict:** the design data looks like a fair machine. I am handing in the five least-weak candidates, each with a low probability of being real; I put roughly 20% on at least one of them being real.

## 1. What I looked at

I examined roughly 350 statistics (many correlated). About 8 had |z| > 2.5 where about 4 would be expected by chance.

| Physical question | What I tested | Result |
|---|---|---|
| Biased balls | Frequency of each number, per machine and pooled; Súper Balota frequencies per machine | Main numbers flat (chi-square p 0.79–0.91). Baloto Súper Balota chi-square p = 0.05, driven by ball 11; revancha flat |
| Bias that persists | Split-half, thirds, interleaved and consecutive-year correlations of frequencies; baloto vs revancha frequency correlation | All about zero (cross-machine r = 0.07) |
| Equipment changes, epochs | Year × number homogeneity; per-year chi-square; 2023–24 vs earlier | Nothing (p 0.78–0.95) |
| Weekdays | Wednesday vs Saturday, numbers and Súper Balota | Numbers flat; Súper Balota p ≈ 0.09 on each machine, not used |
| Same machine, earlier draws | Overlap at lags 1–8; n±1 and n±2 carry-over; gap-since-last-appearance distribution | Nothing beyond one z = −2.1 |
| Other machine, same or earlier nights | Overlap matrix for night lags 1–8 in all four directions (32 cells) | Extremes −2.92, +2.96, −2.59; chi-square of the whole matrix p ≈ 0.055 |
| Loading from racks, neighbours | 22 within-draw features per machine (consecutive pairs, gaps, sum, range, decades, last digits, parity); all 42 number differences; rack widths 3–15 by row and column | Consecutive pairs only z ≈ +1; same last digit z = +2.6 |
| Slow drift, ball sets | Rolling-window dispersion (10–80 draws); summed overlap within 1–64 draws | Slightly too even: 7 of 8 window z-scores negative |
| Súper Balota chamber | Repeats at lags 1–5, cross-machine equality, relation to main numbers | Nothing |
| Ink and loading order | Single-digit vs two-digit numbers, numbers containing an 8, linear trend by number | Nothing |
| Common nightly factor | Same-night correlation between machines of sum, min, max, range | Nothing (sum r = 0.05) |

## 2. Candidates

The z-scores are against 400 simulated fair histories with the same dates.

| Claim | Direction | Design data | Fair | z | p_real |
|---|---|---|---|---|---|
| `sb11-baloto`: Súper Balota 11 on the baloto machine | + | 70 of 785 (8.9%) | 6.25% | +3.1 to +3.3 | 0.08 |
| `same-last-digit-pairs`: pairs sharing a last digit per draw | + | 0.852 | 0.797 | +2.6 | 0.05 |
| `baloto-avoids-prev-revancha`: overlap of baloto with the previous night's revancha | − | 0.508 | 0.581 | −2.7 to −2.9 | 0.05 |
| `cold-38-17`: appearances of 38 and 17 per draw | − | 0.188 | 0.231 | −4.0 raw | 0.04 |
| `anti-repeat-32`: mean overlap with each of the 32 preceding draws, machines interleaved | − | 0.5728 | 0.5814 | −2.6 to −2.85 | 0.03 |

- **`sb11-baloto`**: it is the most extreme of 32 ball-by-machine cells, so the family-wise p is about 0.06. Both halves are elevated (37 and 33 against about 24.5 expected each). Revancha's ball 11 is flat (43 against 45.6).
- **`same-last-digit-pairs`**: the two machines agree (+1.86 and +1.88), and differences of 10, 20 and 30 are each elevated on both. Width 10 was the only one that stood out among the 26 rack layouts scanned. The mechanism would be rack columns.
- **`baloto-avoids-prev-revancha`**: below expectation in 6 of 8 years and in both halves (0.481 and 0.534). It is the most extreme of the 32 cross-lag cells, and the same matrix also holds a +2.96 and a −2.59 with no coherent ball-set rotation story.
- **`cold-38-17`**: these were picked as the two coldest of 43, and that selection alone would give about −2.8. The real evidence is that baloto's two coldest numbers are also cold on revancha (z = −1.6 and −1.4, joint one-sided p ≈ 0.02).
- **`anti-repeat-32`**: this is the best of 7 window lengths, and I have no good physical mechanism for it. The only operational one I can offer is that sets showing hot numbers get retired.

## 3. The Python file

The file below is exactly what I ran. Each `stat` takes under 2 ms on 1 515 draws, and `pick` about 0.4 ms. `pick` was replayed over the last 150 design nights and is deterministic and valid. On the full design data it returns `[([1, 11, 21, 31, 41], 11), ([2, 12, 22, 32, 42], 13)]`.

```python
import numpy as np

def _sb11_baloto(draws):
    b = [d for d in draws if d["juego"] == "baloto"]
    if not b:
        return 0.0
    return sum(1 for d in b if d["sb"] == 11) / float(len(b))

def _same_last_digit_pairs(draws):
    if not draws:
        return 0.0
    tot = 0
    for d in draws:
        c = [0] * 10
        for n in d["nums"]:
            c[n % 10] += 1
        tot += sum(k * (k - 1) // 2 for k in c)
    return tot / float(len(draws))

def _baloto_vs_prev_revancha(draws):
    bal, rev = {}, {}
    for d in draws:
        (bal if d["juego"] == "baloto" else rev)[d["fecha"]] = d["nums"]
    dates = sorted(set(bal) | set(rev))
    tot, n = 0, 0
    for prev, cur in zip(dates, dates[1:]):
        if prev in rev and cur in bal:
            tot += len(set(rev[prev]) & set(bal[cur]))
            n += 1
    return tot / float(n) if n else 0.0

def _cold_38_17(draws):
    if not draws:
        return 0.0
    return sum((38 in d["nums"]) + (17 in d["nums"]) for d in draws) / float(len(draws))

def _anti_repeat_32(draws):
    n = len(draws)
    if n < 2:
        return 0.0
    M = np.zeros((n, 43), dtype=np.int32)
    for i, d in enumerate(draws):
        for x in d["nums"]:
            M[i, x - 1] = 1
    tot, pairs = 0, 0
    for lag in range(1, min(32, n - 1) + 1):
        tot += int((M[lag:] * M[:-lag]).sum())
        pairs += n - lag
    return tot / float(pairs)

CLAIMS = [
    {"name": "sb11-baloto", "what": "Super Balota 11 comes out more often than 1 in 16 on the baloto machine.",
     "direction": "+", "stat": _sb11_baloto, "p_real": 0.08},
    {"name": "same-last-digit-pairs", "what": "A draw holds more pairs of numbers sharing a last digit (10/20/30 apart, same rack column) than a fair draw.",
     "direction": "+", "stat": _same_last_digit_pairs, "p_real": 0.05},
    {"name": "baloto-avoids-prev-revancha", "what": "Tonight's baloto shares fewer numbers with the previous night's revancha than chance (25/43).",
     "direction": "-", "stat": _baloto_vs_prev_revancha, "p_real": 0.05},
    {"name": "cold-38-17", "what": "Numbers 38 and 17 appear less often than 5/43 each, on both machines.",
     "direction": "-", "stat": _cold_38_17, "p_real": 0.04},
    {"name": "anti-repeat-32", "what": "Each draw shares fewer numbers with the 32 draws before it (both machines interleaved) than chance: frequencies are too even.",
     "direction": "-", "stat": _anti_repeat_32, "p_real": 0.03},
]

_FAMILIES = [[1, 11, 21, 31, 41], [2, 12, 22, 32, 42], [3, 13, 23, 33, 43]]

def pick(draws):
    """Two tickets for the night after the last draw in `draws`."""
    # Super Balota: the two most frequent over both machines (11 first on the design data).
    sbc = [0] * 17
    for d in draws:
        sbc[d["sb"]] += 1
    order = sorted(range(1, 17), key=lambda s: (-sbc[s], abs(s - 11), s))
    sb1, sb2 = order[0], order[1]
    # Main numbers: two of the three five-number same-last-digit families, preferring the
    # families with fewest numbers in the previous night's revancha, then fewest recent hits.
    last_rev = set()
    for d in reversed(draws):
        if d["juego"] == "revancha":
            last_rev = set(d["nums"])
            break
    recent = [0] * 44
    for d in draws[-32:]:
        for x in d["nums"]:
            recent[x] += 1
    total = [0] * 44
    for d in draws:
        for x in d["nums"]:
            total[x] += 1
    def score(i):
        f = _FAMILIES[i]
        return (len(last_rev & set(f)), sum(recent[x] for x in f), -sum(total[x] for x in f), i)
    fam = sorted(range(3), key=score)
    return [(list(_FAMILIES[fam[0]]), sb1), (list(_FAMILIES[fam[1]]), sb2)]
```

How `pick` uses the findings:
- **Main numbers:** each ticket is one of the three five-number same-last-digit families, so all ten pairs on a ticket share a last digit. Neither 38 nor 17 can appear.
- **Which two families:** the ones with fewest numbers in the previous night's revancha, then fewest hits in the last 32 draws.
- **Súper Balota:** the two most frequent over both machines so far, currently 11 and 13.

If the machine is fair this costs nothing in expected value.

## 4. Files read

Only `/tmp/claude-0/s/310785808759/scratchpad/patterns/Q/diseno.csv`. I created no scratch files (all Python ran from stdin), opened nothing else on the machine, and did not search the web.
