---
name: problem-44-inferential-regression-slope
title: Is the slope more than chance, and where should one measure? (error of a slope)
tags: [statistics, regression]
difficulty: Intermediate
---

## Statement

Put a line through ten points, and it has a slope. It has one also if the points are pure chance. So a slope alone says little. One needs to know how much it would vary if the ten points were measured again. That is its *standard error*, and it can be calculated from the same ten points.

With $\bar x$ as the mean of the $x_i$ and $S = \sum (x_i - \bar x)^2$:

$$b = \frac{\sum (x_i - \bar x)(y_i - \bar y)}{S}, \qquad s^2 = \frac{\sum (y_i - \hat y_i)^2}{N - 2}, \qquad \text{error}(b) = \frac{s}{\sqrt S}$$

The formula has a surprise in it. The error does not depend on the slope, and it falls with $S$: the further apart the places $x_i$ lie, the better the slope is known. So one can plan before one measures.

![The lines from 60 repeated experiments with ten points each, evenly spread and at both ends](plot.svg)

Write two functions.

- `slope(x, y)` returns the triple `(b, error, p)` for two arrays of shape $(N,)$. `p` is the probability of a slope that is at least as far from 0 if there is none in truth: twice the tail of Student's t distribution with $N - 2$ degrees of freedom above $|b| / \text{error}$. `scipy.stats.t.sf(t, df)` gives the tail.
- `planned_error(x, sigma)` returns the error that a slope will have if one measures at the places `x` and each value has the noise `sigma`: $\sigma / \sqrt S$. No data are needed for it.

### Example

```python
rng = np.random.default_rng(51)
even = np.linspace(0, 10, 10)
ends = np.array([0.0] * 5 + [10.0] * 5)
for name, x in (("even", even), ("ends", ends)):
    y = 20 + 0.3 * x + rng.normal(0, 1, 10)
    b, error, p = slope(x, y)
    print(f"{name}: slope {b:.2f} ± {error:.2f}, p = {p:.3f},"
          f" planned {planned_error(x, 1.0):.3f}")
```

```text output
even: slope 0.29 ± 0.10, p = 0.023, planned 0.099
ends: slope 0.26 ± 0.06, p = 0.004, planned 0.063
```

### Rules

- $N$ is at least 3, and not all $x_i$ are equal.
- The points do not lie exactly on a line, so $s$ is above 0. The tests allow for rounding.

### Hints

<details>
<summary>Hint 1: the residuals</summary>

The line goes through the point $(\bar x, \bar y)$. So the residual is $(y_i - \bar y) - b\,(x_i - \bar x)$, without any constant to calculate.

</details>

<details>
<summary>Hint 2: two tails</summary>

A slope can be far from 0 on both sides. `2 * t.sf(abs(b) / error, N - 2)` counts both.

</details>

## Theory

### Why N - 2?

The line was fitted to the same points, with two numbers, and so it lies closer to them than the true line does. With two points, it would go through both, and all residuals would be 0, however large the noise is. Dividing by $N - 2$ corrects this on average.

### Where to measure

$b$ is a weighted sum of the $y_i$, with the weights $(x_i - \bar x) / S$. Each $y_i$ brings its noise with it, and so the variance of $b$ is $\sigma^2 \sum (x_i - \bar x)^2 / S^2 = \sigma^2 / S$.

With all points at both ends, $S$ is as large as it can be. For ten points between 0 and 10, it is 250 in place of 102, and the error is smaller by a third. To get this with evenly spread points, one would need 28 of them.

## Explanation

The two ends have a price. If the truth is a curve, points at the ends cannot show it, and the line looks perfect. So one measures at the ends only if one is sure that it is a line, and puts a few points into the middle to check this.

A small `p` says that a slope of 0 does not fit to the data. It does not say that the slope is large. With a million points, a slope that nobody would care about has a tiny `p`. So one gives the slope with its error, and lets `p` be.

A line through past data does not say what happens if one *changes* $x$. The ice cream that is sold goes up with the number of sunburns.

`scipy.stats.linregress` returns the same three numbers, and `statsmodels` a whole table of them for many columns.

## Afterwards

<details>
<summary>What makes the slope of a regression line more certain?</summary>

Less noise, more points, and points that lie further apart along x. The error is the noise divided by the square root of the sum of squared distances from the mean of x.

</details>

<details>
<summary>Why should one not measure only at the two ends?</summary>

There, a curve cannot be told from a line. A few points in the middle show whether the line is right at all.

</details>
