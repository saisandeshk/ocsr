---
name: data-science-pandas-groupby-aggregate
title: What a group-by does inside
tags: [tables, numpy]
difficulty: Intermediate
---

## Statement

`df.groupby("city")["price"].mean()` runs over millions of rows in a blink. How? Not with a loop over the cities that searches all rows each time. It works in two steps: first every label is turned into a small integer, its *code*. Then one pass over the rows adds each value to the box with the number of its code.

Write both steps, without pandas:

- `factorize(labels)`: a pair `(codes, uniques)`. `uniques` is the list of the different labels in the order in which they first appear, and `codes` is an integer array with the position of each row's label in this list.
- `group_mean(codes, values, groups)`: the mean of `values` in each of the `groups` groups, a float array with the shape `(groups,)`. Values that are `nan` are left out.

### Example

```python
cities = ["Rome", "Oslo", "Rome", "Lima", "Oslo", "Rome"]
price = np.array([10.0, 4.0, 20.0, 7.0, np.nan, 30.0])
codes, uniques = factorize(cities)
print(codes, uniques)
print(group_mean(codes, price, len(uniques)))
```

```text output
[0 1 0 2 1 0] ['Rome', 'Oslo', 'Lima']
[20.  4.  7.]
```

### Rules

- `factorize` goes over the labels once. The labels can be anything that fits into a dictionary.
- `group_mean` has no loop, neither over the rows nor over the groups.
- A group without a single number gets `nan`, without a warning from NumPy.
- `values` is not changed.

### Hints

<details>
<summary>Hint 1: a dictionary that numbers its keys</summary>

A new label gets the number of labels seen so far. `d.setdefault(label, len(d))` returns the old number or enters the new one.

</details>

<details>
<summary>Hint 2: adding into boxes</summary>

`np.bincount(codes)` counts how often each code occurs. With `weights=values`, it adds up the values instead. `minlength` makes sure that groups at the end are not lost.

</details>

## Theory

### Why two steps?

Texts are expensive to compare, and their hash has to be computed for each row. Small integers can be used directly as an address: `sums[code] += value` is one addition in memory. So the texts are touched once, and everything after that is a tight loop over two arrays.

The slow way, `values[labels == city]` for each city, reads all $N$ rows for each of the $G$ groups. That is $N \cdot G$ comparisons, instead of $N$ steps. With a million rows and ten thousand cities, this is the difference between a blink and an hour.

### Which aggregates work like this?

Everything that can be built from sums: the count, the sum, the mean, the variance (with a third box for the squares). The minimum and the maximum need one box too. The median does not: it needs all values of a group side by side, which means sorting. That is why `groupby().median()` is much slower.

## Explanation

The sum and the count come from two calls of `np.bincount`, and the mean is their quotient. For a group without numbers, that is 0/0, and the solution sets it to `nan` on purpose.

pandas has the first step as `pd.factorize`. A column of the type `category` has already done it: it stores the codes, so a group-by on it skips the expensive part, and the column needs less memory.

`df.groupby(...).apply(f)` leaves this fast way. It cuts the table into pieces and calls a Python function for each. Look for an aggregate that is built in first.

## Afterwards

<details>
<summary>What are the two steps of a group-by?</summary>

Give each label a small integer, and then add each value into the box with this number, in a single pass over the rows.

</details>

<details>
<summary>Why is a mean per group fast and a median per group slow?</summary>

The mean can be built from two running sums. The median needs all values of a group together, in sorted order.

</details>
