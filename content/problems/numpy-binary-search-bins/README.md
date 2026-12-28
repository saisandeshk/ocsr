---
name: numpy-binary-search-bins
title: One euro more, and less in your pocket? (brackets with searchsorted)
tags: [numpy, sorting]
difficulty: Intermediate
---

## Statement

"If I earn one euro more, I get into the next tax bracket, and in the end I have less." Many people believe this, and it is wrong. The higher rate holds only for the part *above* the limit. With the limits 0, 12,000 and 45,000 and the rates 0, 20 and 35 percent, somebody with 50,000 pays nothing for the first 12,000, 20 percent of the next 33,000, and 35 percent of the last 5,000.

A program for a million people should do this without a loop. The question behind it is: into which drawer does each number belong? The drawers have different widths, so one cannot divide. One has to search in the sorted list of limits, and `np.searchsorted` does it for all numbers at once.

Write two functions. `limits`, $(K,)$, is ascending and begins with 0. The drawer $k$ goes from `limits[k]` up to `limits[k + 1]`, and the last one has no end.

- `drawer(values, limits)` returns the number of the drawer for each value, $(N,)$. A value that is equal to a limit belongs to the drawer that begins there.
- `tax(income, limits, rates)` returns the tax for each income, $(N,)$. `rates`, $(K,)$, holds the share that is taken from the part of the income in each drawer.

### Example

```python
limits = np.array([0.0, 12_000, 45_000])
rates = np.array([0.0, 0.20, 0.35])
income = np.array([0, 12_000, 44_999, 45_000, 45_001, 50_000.0])
print(drawer(income, limits))
paid = tax(income, limits, rates)
print(paid.round(2).tolist())
print("left of each step up:", np.diff(income - paid).round(2).tolist())
```

```text output
[0 1 1 2 2 2]
[0.0, 0.0, 6599.8, 6600.0, 6600.35, 8350.0]
left of each step up: [12000.0, 26399.2, 0.8, 0.65, 3249.35]
```

### Rules

- Incomes are at least 0.
- No loop over the people. For a million of them and 50 limits, less than a second.

### Hints

<details>
<summary>Hint 1: which side?</summary>

`np.searchsorted(limits, v, side="right")` counts how many limits are smaller than or equal to `v`. What is the number of the drawer, if there is always at least one?

</details>

<details>
<summary>Hint 2: what is known in advance</summary>

Everybody in the drawer $k$ pays the same for all drawers below it. This sum can be calculated once for each drawer, with `np.cumsum`. What is left is the part above the lower limit.

</details>

## Theory

### A search and a table

The tax is a line that bends at each limit. On each piece it is `base + rate * (income - limit)`. The three numbers of a piece are looked up with the number of the drawer: `base[k]`, `rates[k]` and `limits[k]`. So the whole calculation is one search and three looks into a table, for all people at once.

The search halves the list again and again. With 50 limits it needs 6 steps for each person, with a million limits 20.

### Left or right

If a value is equal to a limit, `side="left"` puts it before the limit and `side="right"` behind it. For the tax, it makes no difference, since the line has no jump. For ages it does: whoever is exactly 18 belongs to the adults. In data, equal values are frequent, and such a mistake shifts all of them by one drawer. `np.digitize` and `pandas.cut` have the same switch, and their defaults differ.

## Explanation

The last line of the example says what is left of each step up. From 44,999 to 45,000 it is 80 cents, and from there on 65. One euro more is never less in the pocket.

There are real cases in which more income does leave less: when a support ends at a limit all at once. That is a jump and not a bend, and there it does matter to which side the limit belongs.

The same pattern draws random numbers with given probabilities: add the probabilities up, throw a number between 0 and 1, and search for the drawer. It also finds the price for an amount, the grade for a number of points, and the partition of a database in which a day lies.

## Afterwards

<details>
<summary>How do you sort a million numbers into drawers of different widths without a loop?</summary>

With np.searchsorted on the sorted list of limits. It returns for each number how many limits lie below it.

</details>

<details>
<summary>What does the argument side of np.searchsorted decide?</summary>

Where a number belongs that is equal to one of the limits: before it, with "left", or behind it, with "right".

</details>
