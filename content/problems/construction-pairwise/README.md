---
name: construction-pairwise
title: A million combinations, and twenty test runs (pairwise testing)
tags: [software construction, testing]
difficulty: Intermediate
---

## Statement

A program has 13 settings with three values each. That makes $3^{13} = 1{,}594{,}323$ combinations, and nobody tests them all. But most mistakes that depend on settings need only one or two of them: this browser *together with* that way to pay. So one asks for less: for every two settings, each pair of their values has to occur in some run. One run covers a pair for *every* two settings at once, 78 pairs here. That is why few runs are enough.

`settings` is a dictionary from the name of each setting to the list of its values. A *run* is a dictionary with one value for each setting. A *pair* is a `frozenset` of two tuples `(name, value)` with different names.

Write two functions.

- `missing(settings, runs)` returns the set of all pairs that occur in none of the runs.
- `plan(settings)` returns a list of runs in which every pair occurs, and it should be short. The shortest one is very hard to find. A good one comes from a greedy method: begin each run with a pair that is still missing. Then go through the other settings, and give each the value that makes the most missing pairs with the values chosen so far.

### Example

```python
shop = {
    "browser": ["Firefox", "Chrome", "Safari"],
    "pay": ["card", "bill", "gift"],
    "login": ["yes", "no"],
    "coupon": ["yes", "no"],
}
first = {"browser": "Firefox", "pay": "card", "login": "yes", "coupon": "no"}
print(len(missing(shop, [])), len(missing(shop, [first])))
print(missing(shop, plan(shop)), len(plan(shop)) < 3 * 3 * 2 * 2)
many = {f"setting {i}": [0, 1, 2] for i in range(13)}
print(3**13, len(plan(many)) <= 35)
```

```text output
37 31
set() True
1594323 True
```

The first run removes six pairs of 37, one for each two of the four settings.

### Rules

- There are at least two settings, and each has at least one value. The values of a setting differ from each other, and all can be put into a set.
- Two settings may have the same values. A pair says which value belongs to which.
- Each run of `plan` has all settings and nothing else.
- For two settings, the shortest plan has every combination once, and yours has to have that length too.
- `plan` needs at most 16 runs for 10 settings with 2 values, 30 runs for 30 settings with 2 values, 30 runs for settings with 5, 4, 3, 2, 2 and 2 values, and 35 runs for 13 settings with 3 values. The greedy method stays below these numbers.
- The settings and runs that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: all pairs that there are</summary>

`itertools.combinations(settings, 2)` gives every two names, and `itertools.product` every two values. The pairs of one run are the combinations of its entries, `run.items()`.

</details>

<details>
<summary>Hint 2: a set of what is still to do</summary>

`plan` can begin with everything that is missing when there are no runs. After each run, take away the pairs that it covers. When is the plan complete, and why does each run bring at least one new pair?

</details>

<details>
<summary>Hint 3: when two values are equally good</summary>

Often several values make equally many missing pairs. If you always take the first one, the later values are left over until the end. Which value should win, if you look at all pairs that are still missing?

</details>

## Theory

### Why so few are enough

The number of runs is at least the product of the two largest numbers of values, since all of *their* pairs need a run of their own. For 13 settings with three values, that is 9. More settings make more pairs, but each run also covers more of them: with $k$ settings, a run has $k(k-1)/2$ pairs.

A random run contains a given pair of three-valued settings with the probability $1/9$. After $N$ random runs, about $(8/9)^N$ of all pairs are left. This falls exponentially, while the number of pairs grows only with $k^2$. So the number of runs that one needs grows with the *logarithm* of the number of settings. The solution shown here needs this many:

| settings | combinations | runs |
| --- | --- | --- |
| 10 with 2 values | 1,024 | 10 |
| 30 with 2 values | 1,073,741,824 | 12 |
| 100 with 2 values | $1.3 \cdot 10^{30}$ | 16 |
| 13 with 3 values | 1,594,323 | 21 |

The best plans known are shorter, for example 15 runs for the last line. They come from algebra or a long search.

## Explanation

For each new run, the first missing pair is the seed, so every run makes progress and the loop has to end. The rest is a chain of small decisions, each the best for this moment. If two values make equally many new pairs, the one that occurs in more missing pairs wins. This second question looks like a detail. Without it, the plan for 13 settings has 30 runs in place of 21, and the one for 100 switches has 68 in place of 16.

How much does one miss? Studies of failures in real systems, made at the American institute for standards, found that between about half and nearly all of them were triggered by one or two settings, depending on the program, and none by more than six. So pairs are a good beginning and no proof. The same method works for all triples, with more runs.

Some pairs make no sense, such as Safari with Linux. Real tools take rules for what is forbidden. In a plan without them, a run with such a pair is lost, together with all other pairs in it.

The plan says what to run, and not what the right result is. For that, one needs [a promise that can be checked](construction-spec-strength).

## Afterwards

<details>
<summary>What does pairwise testing guarantee, and what not?</summary>

For every two settings, each pair of values was run at least once. A mistake that needs three particular values at the same time may be missed.

</details>

<details>
<summary>Why do 100 switches need hardly more runs than 30?</summary>

Each run covers one pair for every two switches at once. The number of runs grows with the logarithm of the number of settings.

</details>

<details>
<summary>What is the smallest number of runs that is possible at all?</summary>

The product of the two largest numbers of values. All pairs of these two settings need a run of their own.

</details>
