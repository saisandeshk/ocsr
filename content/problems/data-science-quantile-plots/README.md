---
name: data-science-quantile-plots
title: Is that a bell? (quantiles against quantiles)
tags: [visualization, statistics]
difficulty: Intermediate
---

## Statement

A bank looks at how much a price moves each day. The histogram looks like a bell, and so one calculates with a bell: a day as bad as the worst one should come once in ten thousand years. It has come twice in ten. The eye sees the middle of a histogram, and the difference lies at the ends, where there are few values.

A better picture sets each value against the place where it would have to be in a bell. If the data are normal, the points lie on a straight line. If the ends bend away from it, one sees it at once.

![Quantile plots of a bell and of daily price changes: in the second one, both ends leave the line](plot.svg)

Write two functions for values `x` of shape $(N,)$.

- `against_bell(x)` returns a pair `(z, values)`, both $(N,)$: `values` is `x` in ascending order, and `z[i]` is the place that the value number $i$, counted from 0, should have in a standard normal distribution: the $z$ with $\Phi(z) = (i + 0.5) / N$.
- `line(z, values)` returns the pair `(middle, spread)` of the straight line `middle + spread * z` that goes through the quartiles of both: through the point of the lower quartiles and that of the upper ones, with `np.percentile`.

`statistics.NormalDist().inv_cdf(p)` gives the $z$ with $\Phi(z) = p$.

### Example

```python
rng = np.random.default_rng(1)
for name, x in (("bell", rng.normal(0, 1.2, 2500)),
                ("price", rng.standard_t(3, 2500) * 0.9)):
    z, values = against_bell(x)
    middle, spread = line(z, values)
    worst = (values[0] - middle) / spread
    print(f"{name}: spread {spread:.2f}, worst day {values[0]:.1f} %,"
          f" expected at {z[0]:.1f}, is at {worst:.1f}")
```

```text output
bell: spread 1.22, worst day -4.3 %, expected at -3.5, is at -3.5
price: spread 1.04, worst day -18.4 %, expected at -3.5, is at -17.7
```

### Rules

- `x` can be in any order and is not changed.
- The tests allow for rounding.

### Hints

<details>
<summary>Hint 1: the shares</summary>

`(np.arange(N) + 0.5) / N` is always between 0 and 1. With $i/N$ the first one would be 0, and its place in the bell is minus infinity.

</details>

<details>
<summary>Hint 2: a line through two points</summary>

The two points are `(z25, v25)` and `(z75, v75)`. The spread is the difference of the values, divided by the difference of the places.

</details>

## Theory

### Reading the line

If `x` is normal with the mean $\mu$ and the standard deviation $\sigma$, then its value at the share $p$ is $\mu + \sigma z_p$. So the points lie on a line, and one reads $\mu$ and $\sigma$ from it.

| the picture | what it means |
| --- | --- |
| both ends leave the line, the lower one downwards, the upper one upwards | *heavy tails*: extreme values are more frequent than in a bell |
| both ends stay closer to the middle than the line | the values have limits, for example grades |
| a bow, like a smile | the values are skewed to the right, for example incomes. Their logarithm may be a bell |
| steps | the values were rounded |

### Why the line goes through the quartiles

A line through all points, or one with the mean and the standard deviation, is pulled along by the very ends that one wants to judge. The quartiles belong to the middle half of the data, and do not notice what happens outside.

## Explanation

In the example, the worst day of 2,500 is expected 3.5 spreads below the middle. For the prices it is much further away than that. In a bell, such a value practically never comes. This is the mistake behind many calculations of risk: the bell fits well where it does not matter.

Some bending at the ends is normal, since the few extreme values vary a lot from sample to sample. A good habit is to draw the same picture for five samples from a real bell of the same size, and to look whether one's own stands out.

`scipy.stats.probplot` draws such a plot with slightly other shares, and a line through all points.

The plot works for any distribution, and for two samples against each other: the quantiles of one along the bottom, those of the other up the side.

## Afterwards

<details>
<summary>How can one see whether data are normally distributed, better than with a histogram?</summary>

With a quantile plot: each value against the place that it would have in a bell. If the points lie on a line, they are. The ends show what a histogram hides.

</details>

<details>
<summary>In a quantile plot, the lower end bends down and the upper one up. What does this say?</summary>

Extreme values are more frequent than in a bell, on both sides. Probabilities that are calculated with a bell are far too small for them.

</details>
