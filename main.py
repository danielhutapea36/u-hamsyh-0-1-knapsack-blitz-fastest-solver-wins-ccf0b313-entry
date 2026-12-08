#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- hybrid exact solver.

Reads a batch of 0/1 knapsack cases from /input/<id>.in (the only file in
/input) and writes one optimal value per case to /output/<id>.out.
Standard library only, no network, deterministic.

Per case the solver picks the cheapest exact method the case admits
(every case meets at least one of the four bounds in RULES.txt):

  * all usable items fit in W           -> plain sum
  * n * W small                          -> weight DP
  * n * total value small                -> value DP (min weight per value)
  * n small (<= 34)                      -> meet-in-the-middle, Pareto pruned
  * otherwise                            -> branch-and-bound (exact fallback)

Preprocessing (free / impossible items first):
  * positive-value zero-weight items are always taken (free value)
  * zero-value items are dropped; items heavier than W are dropped
  * N == 0 or W == 0 leaves only the free value

Run locally:  python3 main.py --self-test
  (seeded brute-force cross-checks; never runs under the harness,
  where argv is empty and /input exists)
"""

import os
import sys
from bisect import bisect_right

INF = 1 << 62


# ---------------------------------------------------------------- methods

def weight_dp(items, W):
    """Max value with capacity W. items: list of (weight, value), w >= 1.

    Classic 0/1 DP over capacities. Two formulations, picked by W:
    a tight backward loop wins when W is small (few cells per item,
    no allocation), a slice-assignment list comprehension wins when W
    is large (C-speed element work dominates).
    """
    dp = [0] * (W + 1)
    if W <= 1000:
        for w, v in items:
            for c in range(W, w - 1, -1):
                nv = dp[c - w] + v
                if nv > dp[c]:
                    dp[c] = nv
    else:
        for w, v in items:
            # dp[c] = max(dp[c], dp[c - w] + v) for c >= w.
            dp[w:] = [a if a >= b else b
                      for a, b in zip(dp[w:], map(v.__add__, dp[:W + 1 - w]))]
    return dp[W]


def value_dp(items, total_value):
    """Min weight to reach each total value; answer is the largest value
    whose min weight fits. items: list of (weight, value), v >= 1.
    Same small/large split as weight_dp."""
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    if total_value <= 1000:
        for w, v in items:
            for val in range(total_value, v - 1, -1):
                nw = dp[val - v] + w
                if nw < dp[val]:
                    dp[val] = nw
    else:
        for w, v in items:
            dp[v:] = [a if a <= b else b
                      for a, b in zip(dp[v:], map(w.__add__,
                                                   dp[:total_value + 1 - v]))]
    best = 0
    for val in range(total_value, -1, -1):
        if dp[val] <= _value_dp_W[0]:
            best = val
            break
    return best


# value_dp needs W for the final scan; passed via a one-slot cell so the
# hot loop above stays argument-light.
_value_dp_W = [0]


def meet_in_the_middle(items):
    """Exact meet-in-the-middle for small n. items: list of (weight, value)."""
    n = len(items)
    half = n // 2
    left = items[:half]
    right = items[half:]

    def subsets(part):
        sums = [(0, 0)]
        for w, v in part:
            sums += [(sw + w, sv + v) for sw, sv in sums]
        return sums

    def pareto(sums):
        # Sort by weight; keep only entries whose value beats every
        # lighter-or-equal entry (dominated pairs can never be optimal).
        sums.sort()
        out_w = []
        out_v = []
        best = -1
        for w, v in sums:
            if v > best:
                best = v
                out_w.append(w)
                out_v.append(v)
        return out_w, out_v

    lw, lv = pareto(subsets(left))
    rw, rv = pareto(subsets(right))
    best = 0
    for w, v in zip(lw, lv):
        i = bisect_right(rw, _mitm_W[0] - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > best:
                best = tot
    return best


_mitm_W = [0]


def branch_and_bound(items, W):
    """Exact branch-and-bound fallback (fractional-knapsack upper bound).
    Only reached when no bound above applies; kept simple and correct."""
    # Sort by value density, best first.
    items = sorted(items, key=lambda it: it[1] / it[0], reverse=True)
    n = len(items)
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + items[i][1]

    best = [0]
    # Iterative DFS: stack of (index, weight_used, value_so_far).
    stack = [(0, 0, 0)]
    while stack:
        i, used, val = stack.pop()
        if val > best[0]:
            best[0] = val
        if i >= n:
            continue
        # Upper bound: current value + fractional fill of the rest.
        room = W - used
        bound = val
        for j in range(i, n):
            wj, vj = items[j]
            if wj <= room:
                room -= wj
                bound += vj
            else:
                bound += vj * room // wj
                break
        if bound <= best[0]:
            continue
        if suffix[i] + val <= best[0]:
            continue
        w, v = items[i]
        if used + w <= W:
            stack.append((i + 1, used + w, val + v))
        stack.append((i + 1, used, val))
    return best[0]


# ---------------------------------------------------------------- solver

def solve_case(items, W):
    """Exact optimum for one case. items: list of (weight, value)."""
    free = 0
    usable = []
    for w, v in items:
        if v <= 0:
            continue
        if w <= 0:
            free += v  # zero-weight, positive value: always take
        elif w <= W:
            usable.append((w, v))
        # heavier than W: never usable
    if not usable or W <= 0:
        return free

    total_weight = 0
    total_value = 0
    for w, v in usable:
        total_weight += w
        total_value += v
    if total_weight <= W:
        return free + total_value

    n = len(usable)
    cost_w = n * W
    cost_v = n * total_value
    if cost_w <= 2_000_000 and cost_w <= cost_v:
        return free + weight_dp(usable, W)
    if cost_v <= 2_000_000:
        _value_dp_W[0] = W
        return free + value_dp(usable, total_value)
    if cost_w <= 2_000_000:
        return free + weight_dp(usable, W)
    if n <= 34:
        _mitm_W[0] = W
        return free + meet_in_the_middle(usable)
    return free + branch_and_bound(usable, W)


# ---------------------------------------------------------------- I/O

def solve_stream(text):
    """Parse one batch (T, then per case N W + N lines) and solve it."""
    nums = list(map(int, text.split()))
    if not nums:
        return []
    t = nums[0]
    pos = 1
    answers = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            items.append((nums[pos], nums[pos + 1]))
            pos += 2
        answers.append(solve_case(items, W))
    return answers


def main(argv):
    if "--self-test" in argv:
        return 0 if self_test() else 1

    # The harness mounts the batch at /input and collects /output; under
    # the kit's process driver those mounts are stand-ins named by
    # MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR (same as the null entry).
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if os.path.isdir(input_dir):
        names = sorted(f for f in os.listdir(input_dir) if f.endswith(".in"))
        os.makedirs(output_dir, exist_ok=True)
        for name in names:
            with open(os.path.join(input_dir, name), "r") as fh:
                text = fh.read()
            answers = solve_stream(text)
            stem = name[:-3]
            with open(os.path.join(output_dir, stem + ".out"), "w") as fh:
                fh.write("\n".join(map(str, answers)))
                if answers:
                    fh.write("\n")
    else:
        # Local fallback only: the harness always mounts /input.
        answers = solve_stream(sys.stdin.read())
        sys.stdout.write("\n".join(map(str, answers)))
        if answers:
            sys.stdout.write("\n")
    return 0


# ---------------------------------------------------------------- self-test

def _brute(items, W):
    best = 0
    n = len(items)
    for mask in range(1 << n):
        w = 0
        v = 0
        for i in range(n):
            if mask >> i & 1:
                w += items[i][0]
                v += items[i][1]
        if w <= W and v > best:
            best = v
    return best


def self_test():
    import random

    rng = random.Random(20261208)
    checked = 0
    # 1. Brute-force cross-check on small random instances.
    for trial in range(300):
        n = rng.randrange(0, 13)
        W = rng.randrange(0, 61)
        items = [(rng.randrange(0, 41), rng.randrange(0, 101))
                 for _ in range(n)]
        got = solve_case(items, W)
        want = _brute(items, W)
        if got != want:
            print(f"FAIL brute trial {trial}: items={items} W={W} "
                  f"got={got} want={want}")
            return False
        checked += 1
    # 2. Cross-method agreement on larger random instances.
    for trial in range(60):
        n = rng.randrange(20, 45)
        W = rng.randrange(100, 900)
        items = [(rng.randrange(1, W // 2 + 1), rng.randrange(0, 1000))
                 for _ in range(n)]
        a = solve_case(items, W)
        b = weight_dp([(w, v) for w, v in items if 0 < v and w <= W], W)
        free = sum(v for w, v in items if w <= 0 and v > 0)
        if a != free + b:
            print(f"FAIL cross-check trial {trial}: got={a} weight_dp={free + b}")
            return False
        checked += 1
    # 3. Edge cases with known answers.
    edges = [
        ([], 0, 0),
        ([], 5, 0),
        ([(10, 100)], 5, 0),
        ([(5, 10), (4, 40), (6, 30)], 10, 70),
        ([(0, 7), (5, 10)], 5, 17),
        ([(3, 0), (2, 5)], 2, 5),
        ([(10**12, 10**9), (10**12 - 1, 999999999)], 10**18,
         10**9 + 999999999),
    ]
    for items, W, want in edges:
        if solve_case(items, W) != want:
            print(f"FAIL edge: items={items} W={W}")
            return False
        checked += 1
    print(f"self-test OK: {checked} checks passed")
    return True


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
