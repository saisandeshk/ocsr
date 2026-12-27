---
name: numpy-elementwise-operations
title: Think in whole arrays
tags: [numpy, vectorization]
difficulty: Beginner
---

## Statement

In plain Python you say what happens to one number and put a loop around it. In NumPy you say what happens to the whole array: `a * b` multiplies element by element, `a[1:]` is everything without the first, `a[:-1]` everything without the last. With these three things, most loops over numbers disappear.

Take the price of a share, one number for each day. Write two functions, without a loop and without a comprehension.

`growth(prices)` returns the relative change from each day to the next: 0.1 if the price has risen by a tenth. For $N$ days there are $N - 1$ changes:

$$g_i = \frac{p_{i+1}}{p_i} - 1$$

`drawdown(prices)` returns for each day how far the price is below the highest one *so far*, as a share of it: 0 on a day with a new record, $-0.25$ if a quarter is lost.

```text
price             100   120    90   150   120
highest so far    100   120   120   150   150
drawdown            0     0 -0.25     0  -0.2
```

### Example

```python
prices = np.array([100.0, 120.0, 90.0, 150.0, 120.0])
print(growth(prices))
print(drawdown(prices))
```

```text output
[ 0.2        -0.25        0.66666667 -0.2       ]
[ 0.    0.   -0.25  0.   -0.2 ]
```

### Rules

- Prices are above 0 and may be whole numbers. The array is not changed.
- With a single day there is no growth: return an empty array.

### Hints

<details>
<summary>Hint 1: each element and its neighbor</summary>

Write the array twice, one below the other, and move the lower one by one place. Which two slices stand below each other then?

</details>

<details>
<summary>Hint 2: the highest so far</summary>

`np.cumsum` adds up as it goes. For the maximum, NumPy has the same idea under another name: every function that joins two numbers, such as `np.maximum`, has a method `accumulate`.

</details>

## Theory

### What makes it fast

A Python loop asks for each number: what type is it, what does `*` mean for this type, where do I put the result? For a NumPy array these questions are asked once, since all elements have the same type. Then a loop in C goes through the memory, and the processor multiplies four or eight numbers at once. For a million numbers this is about a hundred times faster.

### Slices instead of indexes

A loop over `prices[i + 1] / prices[i]` needs care at the end, where `i + 1` does not exist. `prices[1:] / prices[:-1]` cannot run over the end. Both slices have the length $N - 1$ by themselves, and neither copies anything.

This pattern, an array against itself moved by one, comes up everywhere: differences, changes of sign, where a new group begins.

## Explanation

`np.maximum.accumulate(prices)` returns the running maximum. `np.maximum` compares two arrays at each place. `np.max` is something else: it returns one number for all.

Dividing whole numbers with `/` gives floats, so whole prices need no special care. `//` would cut off.

`np.diff(prices) / prices[:-1]` is the same growth in another form. Pandas has `pct_change()` for it and `cummax()` for the running maximum.

## Afterwards

<details>
<summary>How do you divide each element by the one before it, without a loop?</summary>

`a[1:] / a[:-1]`

</details>

<details>
<summary>What is the difference between `np.max(a)`, `np.maximum(a, b)` and `np.maximum.accumulate(a)`?</summary>

The largest number of all, the larger one of two at each place, and the largest so far at each place.

</details>
