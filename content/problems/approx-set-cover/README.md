---
name: approx-set-cover
title: A greedy choice that proves how good it is (set cover)
tags: [approximation, greedy, duality]
difficulty: Intermediate
---

## Statement

Which stations have to be built so that every village is near one? Which tests have to run so that every line of the program is executed? There are sets with a cost each, and together the chosen ones have to contain everything. The cheapest choice is hard to find: nobody knows a method that is always fast. A greedy method gives a good choice. And if one keeps a record of who pays for what, the same run also yields a proof of how much *any* choice must cost.

- `greedy_cover(sets, costs)`: as long as something is not covered yet, take the set with the lowest cost for each element that it *newly* covers. These elements share its cost equally. The share is the *price* of the element, and it never changes again. Returns `(chosen, price)`: the numbers of the chosen sets in the order in which they were taken, and a dictionary from element to price.
- `lower_bound(sets, costs, price)` turns prices into a number that no choice can stay below:

$$\text{bound} = \frac{\sum_e y_e}{\max_S\ \frac{1}{c_S} \sum_{e \in S} y_e}$$

Here $y_e$ is the price of the element $e$, and $c_S$ the cost of the set $S$. The maximum goes over all sets, the chosen ones and the others.

`trap(k)` is given. It returns `(sets, costs)` for which the greedy method does badly.

### Example

A small case. Then the trap: two sets would be enough, for any `k`.

```python
sets = [{1, 2, 3}, {3, 4}, {4, 5, 6}, {1, 4}]
costs = [3.0, 1.0, 6.0, 4.0]
chosen, price = greedy_cover(sets, costs)
print(chosen, sum(costs[i] for i in chosen))
print(sorted(price.items()))
print(round(lower_bound(sets, costs, price), 3))
for k in (3, 6, 12):
    sets, costs = trap(k)
    chosen, price = greedy_cover(sets, costs)
    print(k, len(chosen), round(lower_bound(sets, costs, price), 3))
```

```text output
[1, 0, 2] 10.0
[(1, 1.5), (2, 1.5), (3, 0.5), (4, 0.5), (5, 3.0), (6, 3.0)]
8.571
3 3 2.0
6 6 2.0
12 12 2.0
```

The first choice costs 10, and none can cost less than 8.571. The best one costs 9: the sets 0 and 2.

### Rules

- What has to be covered is the union of all sets. If several sets have the lowest cost for each new element, the one with the smallest number is taken.
- All costs are greater than 0. A set may be empty; it is never chosen.
- The sum of the prices is the cost of the chosen sets, apart from rounding.
- If there is nothing to cover, the results are `([], {})` and a bound of `0.0`.
- `sets` and `costs` are not changed.

### Hints

<details>
<summary>Hint 1: what is new?</summary>

Keep a set with the elements that are not covered yet. `s & left` is what the set `s` would add. Which sets must not take part in the comparison?

</details>

<details>
<summary>Hint 2: the first of the smallest</summary>

`min` with a `key` returns the first one if several are equal. So let it run over the numbers of the sets, in their order.

</details>

## Theory

### Why the prices prove something

Take any numbers $y_e \ge 0$, and suppose no set is overcharged: $\sum_{e \in S} y_e \le c_S$ for every $S$. Then every way to cover everything costs at least $\sum_e y_e$. For if the sets $S_1, S_2, \dots$ cover all elements, then

$$c_{S_1} + c_{S_2} + \dots \;\ge\; \sum_{e \in S_1} y_e + \sum_{e \in S_2} y_e + \dots \;\ge\; \sum_e y_e$$

since each element occurs in at least one of the sums. The greedy prices do overcharge some sets. So one divides all of them by the largest excess, and then they do not any more. That is the formula above. One gets a proof without knowing the best choice.

In the language of linear programs, the prices are a solution of the *dual* problem, and this is weak duality.

### How bad can it get?

Look at one set $S$ with $k$ elements, and number them in the order in which they get covered, the last one first. When the element with the number $i$ is covered, at least $i$ elements of $S$ were still open. So $S$ itself offered a price of at most $c_S / i$, and the greedy method took one that is not higher. Together:

$$\sum_{e \in S} y_e \le c_S \left(1 + \tfrac12 + \tfrac13 + \dots + \tfrac1k\right) = c_S\, H_k$$

So the excess is at most $H_k \approx \ln k + 0.58$, and the greedy choice costs at most $H_k$ times the best one, where $k$ is the size of the largest set.

## Explanation

The trap has two long rows, and columns that take half of what is left of both. Each column is a little better at its moment than a row, and so the greedy method takes $k$ columns. With more elements it gets worse without limit, but only with the logarithm of their number.

This is as good as it gets. If some fast method always came within $0.99 \ln n$ of the best, for $n$ elements, then P would be equal to NP.

The point to take home is the pair of numbers. "My choice costs 13" says little. "My choice costs 13, and none costs less than 11" is a result that one can work with. The guarantee $H_k$ holds for the worst case, and the bound is computed for the case at hand, where it is often much better.

A frequent mistake is to compare the costs with the full size of the sets and not with what they newly cover. Another one is to divide by the excess of the *chosen* sets only. Then the bound can be too high, and proves something wrong.

## Afterwards

<details>
<summary>How does the greedy method choose the next set?</summary>

It takes the one with the lowest cost for each element that is not covered yet.

</details>

<details>
<summary>How can prices of elements prove that no cover is cheap?</summary>

If no set costs less than the prices of its elements add up to, then every cover costs at least the sum of all prices.

</details>

<details>
<summary>How far can the greedy cover be from the best one?</summary>

By a factor of at most 1 + 1/2 + … + 1/k for sets with up to k elements, about ln k. No fast method does better in general, unless P equals NP.

</details>
