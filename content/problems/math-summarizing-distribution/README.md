---
name: math-summarizing-distribution
title: What the mean hides
tags: [statistics, data-exploration]
difficulty: Beginner
---

## Statement

A thermometer in a greenhouse reports a mean of 26.7 degrees. That looks fine, and nothing is: some values are missing, and whenever the sensor has lost its power for a moment, it says 85.0. A mean can look healthy while the column is broken. A few more numbers show it.

Write `profile(x)` for a column of $N$ floats, where `nan` marks a missing value. It returns a dictionary:

| Key | Meaning |
| --- | --- |
| `missing` | how many values are missing |
| `mean`, `median` | of the values that are there |
| `top`, `top_count` | the most frequent value, and how often it occurs |
| `far` | how many values lie far out |

"Far out" is measured with the quartiles $q_1$ and $q_3$, the values below which a quarter and three quarters of the numbers lie: below $q_1 - 3\,(q_3 - q_1)$ or above $q_3 + 3\,(q_3 - q_1)$.

### Example

```python
rng = np.random.default_rng(0)
x = rng.normal(22, 1.5, 1000).round(1)
x[rng.random(1000) < 0.06] = 85.0
x[:40] = np.nan
for key, value in profile(x).items():
    print(key, value)
```

```text output
missing 40
mean 26.7
median 22.0
top 85.0
top_count 72
far 72
```

The most frequent value lies far outside, and it occurs exactly as often as anything lies far outside. That is no weather.

### Rules

- `mean` and `median` are rounded to one digit after the point, with `round(float(...), 1)`. `top` is a float, and the counts are of the type `int`.
- Of several values that occur equally often, `top` is the smallest.
- The quartiles are those of `np.quantile` with its default settings.
- There is always at least one value that is not missing. `x` is not changed.

### Hints

<details>
<summary>Hint 1: first the gaps</summary>

Everything except `missing` looks only at the values that are there. Take them out once, at the beginning.

</details>

<details>
<summary>Hint 2: counting equal values</summary>

`np.unique` can return how often each value occurs. It sorts the values, which decides ties the right way.

</details>

## Theory

### Two kinds of middle

The mean uses every value with its full size. One value of 1,000,000 among a thousand ordinary ones moves it by 1,000. The median only asks how many values lie on each side. Move the largest value as far as you like: the median stays.

So the distance between the two says something. In the example, it is almost 5 degrees, three times the scatter of the weather. Either the distribution has a long tail, as incomes have, or something in it is wrong.

### Quartiles instead of the standard deviation

A common rule calls everything beyond 3 standard deviations an outlier. But the outliers blow up the standard deviation, and [hide themselves](math-outlier-detection). The quartiles do not move as long as fewer than a quarter of the values are wrong.

## Explanation

The value 85.0 is real life: a common sensor reports it when it was switched on a moment ago and has not measured yet. Other columns have 0, −1, 99 or 1970-01-01. Such a value shows up as `top` with a count that is much too high for a measurement.

A profile finds strange things. It does not decide what they are. 72 values far out may be an error, or the 72 best customers. Look at the rows before you delete them.

Do this for every column before you train anything, and again whenever new data comes in. pandas' `describe()` shows the mean and the quartiles, but neither the gaps nor the most frequent value.

## Afterwards

<details>
<summary>Mean and median of a column lie far apart. What can that mean?</summary>

A long tail, as with incomes, or wrong values such as a code for "no measurement". The mean follows extreme values, and the median does not.

</details>

<details>
<summary>How do you find a number that stands for "not measured"?</summary>

Look at the most frequent value. In a column of measurements, no exact value should occur much more often than its neighbors.

</details>
