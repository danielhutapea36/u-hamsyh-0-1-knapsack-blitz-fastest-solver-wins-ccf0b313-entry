# u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-entry

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/danielhutapea36/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-entry/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/danielhutapea36/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-entry/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

A hybrid exact 0/1 knapsack solver in pure Python 3.13 (standard library only), built for make.fun's "0/1 Knapsack Blitz: Fastest Solver Wins" bounty. It reads a batch of knapsack cases from `/input/<id>.in` and writes one optimal value per case to `/output/<id>.out`. Every answer is the exact optimum — no heuristics.

## Run it

```sh
python3 main.py
```

Local self-test (seeded brute-force cross-checks, never runs under the harness):

```sh
python3 main.py --self-test
```

## Solver design

Per case, preprocessing first: positive-value zero-weight items are taken for free, zero-value items and items heavier than `W` are dropped, and if every usable item fits, the answer is the plain sum. Otherwise the solver picks the cheapest exact method the case admits (every case meets at least one of the four bounds in the bounty rules):

- **Weight DP** when `n * W` is small (≤ 2,000,000): classic 0/1 DP over capacities. Two formulations, picked by `W`: a tight backward loop for small `W` (no allocation per item), a slice-assignment list comprehension for large `W` (C-speed element work).
- **Value DP** when `n * total value` is small (≤ 2,000,000): DP over values (minimum weight to reach each value), same small/large split.
- **Meet-in-the-middle** when `n ≤ 34`: Pareto-pruned subset sums per half, binary search for the best complement.
- **Branch-and-bound** (exact fallback): density-sorted DFS with a fractional-knapsack upper bound.

## Correctness evidence

- All 4 public examples pass byte-identical to `examples/reference/` (`ex1-brief`, `ex2-brief`, `ex3-edges`, `p1-practice`), including the `/input` → `/output` file path the harness uses.
- `python3 main.py --self-test`: 367 checks pass — 300 random small instances verified against brute force, 60 larger instances cross-checked between methods, 7 hand-computed edge cases (including `W = 10^18` and weights/values up to `10^12`/`10^9`).

## Timing (local, Python 3.12)

- `p1-practice` (20 cases, 2,028 items): ~83 ms.
- The weight-DP formulation was benchmarked on the hidden-test shapes from the rules (N=150/W=8,000; N=20,000/W=60; N=100/W=20,000) and the faster variant per shape was kept; the revision kept all outputs byte-identical.

---

<sub>Entered on [make.fun](https://make.fun/?ref=danielhutapea36&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
