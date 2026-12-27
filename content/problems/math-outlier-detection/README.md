---
name: math-outlier-detection
title: The outlier that hides itself
tags: [statistics, data-cleaning]
difficulty: Beginner
---

## Statement

Ten people were asked for their age, and one answer is 480. A usual rule says: a value is suspicious if it is more than three standard deviations away from the mean. Try it with these ten, and nothing is found. The 480 has pulled the mean towards itself and blown up the standard deviation. It hides behind the numbers that it has spoiled.

Write both rules, and see when each of them works.

`detect_outliers_zscore(x, threshold=3.0)` marks the values whose distance from the mean is larger than `threshold` standard deviations.

`detect_outliers_iqr(x, k=1.5)` works with quartiles. $Q_1$ is the value below which a quarter of the numbers lie, $Q_3$ the one below which three quarters do. The distance between them, the *interquartile range*, says how wide the middle half is. Marked is what lies below $Q_1 - k \cdot \text{IQR}$ or above $Q_3 + k \cdot \text{IQR}$.

Both take an array $(N,)$ and return a mask of the same shape.

### Example

```python
ages = np.array([31.0, 25, 47, 38, 52, 29, 41, 35, 44, 480])
print(ages[detect_outliers_zscore(ages)])
print(ages[detect_outliers_iqr(ages)])
print(round((480 - ages.mean()) / ages.std(), 3))
```

```text output
[]
[480.]
2.995
```

### Rules

- The standard deviation divides by $N$, as `np.std` does, and quartiles are those of `np.percentile`.
- A value exactly at the limit is not marked.
- If all values are equal, nothing is marked, and there is no warning.

### Hints

<details>
<summary>Hint 1: without a division</summary>

$\frac{\lvert x - \mu \rvert}{\sigma} > t$ is the same as $\lvert x - \mu \rvert > t\,\sigma$. What happens with a standard deviation of 0 in each of the two forms?

</details>

<details>
<summary>Hint 2: two sides</summary>

A value is suspicious if it is too low *or* too high. For masks, *or* is written `|`, with brackets around each comparison.

</details>

## Theory

### The rule of three cannot work for ten values

Take $N$ values of which $N - 1$ are equal and one is as far away as you like. Its distance from the mean, measured in standard deviations, is always $\sqrt{N - 1}$, no matter how far it is. For $N = 10$ this is 3. No value among ten can ever be more than three standard deviations away. For $N = 5$ the limit is 2.

A rule that is spoiled by the thing it looks for is not *robust*. One wild value is enough to break the mean and the standard deviation.

### Why quartiles hold

To move $Q_3$, one has to change more than a quarter of the values. A single 480, or a million, only counts as "one value at the upper end". So the limits stay where the normal values put them.

For normally distributed data, the factor 1.5 marks about 0.7% of the values although nothing is wrong with them. In a million rows that is 7,000. A mark is a reason to look and not a reason to delete.

## Explanation

Multiplying instead of dividing takes care of the case in which all values are equal: $0 > 0$ is false, and there is no division by zero.

What should happen to an outlier depends on what it is. An age of 480 is a typing mistake and becomes a gap. An income of ten million may be true, and it is the most important row of the table. Deleting everything that is unusual makes a model that has never seen anything unusual.

In place of the standard deviation, one can use the median of the distances from the median, the *MAD*. It is as robust as the quartiles and keeps the idea of the first rule.

## Afterwards

<details>
<summary>Why does the rule of three standard deviations miss an extreme value among ten?</summary>

The value itself makes the standard deviation large. Among N values, none can be more than $\sqrt{N - 1}$ away, which is 3 for ten.

</details>

<details>
<summary>Why are quartiles robust and the mean is not?</summary>

One value, however extreme, moves a quartile only by one place in the order. It moves the mean as far as it likes.

</details>

<details>
<summary>You have found outliers. What do you do before you delete them?</summary>

Find out what they are. A typing mistake becomes a gap, but a true extreme value can be the most important row.

</details>
