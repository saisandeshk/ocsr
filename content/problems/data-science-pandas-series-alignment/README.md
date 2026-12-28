---
name: data-science-pandas-series-alignment
title: Numbers that find each other by name
tags: [tables, data-cleaning]
difficulty: Beginner
---

## Statement

The sales of May and of June lie in two lists. In May, "Oslo" stands first, in June "Rome", and "Lima" has opened only in June. If you subtract the lists as they are, Oslo's sales are compared with Rome's, and no error tells you. pandas does it differently: before any calculation, it brings both sides into the same order by their *labels*. That is called alignment, and it is a small function.

Write `align(a, b)` for two dictionaries from a label to a number. It returns three things:

- the list of all labels that stand in `a` or in `b`, sorted, each one once,
- the numbers of `a` in this order, as a float array, with `nan` where `a` does not have the label,
- the same for `b`.

After that, any calculation with whole arrays is right.

### Example

```python
may = {"Oslo": 40.0, "Rome": 55.0, "Bonn": 12.0}
june = {"Rome": 60.0, "Lima": 9.0, "Oslo": 38.0}
labels, x, y = align(may, june)
print(labels)
print(y - x)
print(np.nansum(y) - np.nansum(x))
```

```text output
['Bonn', 'Lima', 'Oslo', 'Rome']
[nan nan -2.  5.]
0.0
```

### Rules

- Both arrays have the type `float`, also if all numbers are integers, and also if there are no labels at all.
- The dictionaries are not changed.

### Hints

<details>
<summary>Hint 1: all labels of both</summary>

The keys of a dictionary behave like a set. `a.keys() | b.keys()` is everything that stands in one of them.

</details>

<details>
<summary>Hint 2: a number for a label that is not there</summary>

`dict.get` takes a second argument for this case.

</details>

## Theory

### What should a missing label be?

For Bonn, there is no number in June. Three answers are possible, and only you know which one is right:

- *Unknown.* The shop has not reported yet. Then the difference is unknown too, and `nan` spreads by itself into everything that is computed with it.
- *Zero.* The shop has closed and sold nothing. Then 0 belongs there, and the difference is −12.
- *Not comparable.* Then only labels on both sides should stay.

Alignment gives the first answer, because it is the only one that invents nothing.

## Explanation

pandas does this on every `s1 + s2`, silently. That prevents many mistakes, and causes one: if the labels do not match at all, for instance because one side has the numbers 0, 1, 2 and the other "0", "1", "2", the result is a column full of `nan`. A result that is all `nan` nearly always means that the labels do not fit.

To fill in zeros, pandas has `s1.add(s2, fill_value=0)`. Here, `np.nan_to_num(x)` does it after the alignment.

NumPy arrays have no labels. If you take `.to_numpy()` from two columns and subtract, you are responsible for the order.

## Afterwards

<details>
<summary>What does pandas do before it adds two Series?</summary>

It brings them into the same order by their labels. Where a label is missing on one side, the result is `nan`.

</details>

<details>
<summary>The sum of two columns is nan everywhere. What do you check first?</summary>

Whether their labels match: the type (1 and "1" are different), spaces, upper and lower case, or an index that was never set.

</details>
