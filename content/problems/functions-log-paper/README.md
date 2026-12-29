---
name: functions-log-paper
title: The law of the planets, read off a straight line (logarithmic scales)
tags: [logarithms, functions, data]
difficulty: Intermediate
---

## Statement

For each planet one knows the distance from the sun and the length of its year. Johannes Kepler searched for the connection for many years. On paper with logarithmic scales one sees it at once: the eight planets lie on a straight line, and its slope is $\frac32$.

![The planets on ordinary and on logarithmic scales](plot.svg)

Logarithms turn two kinds of laws into straight lines. A *power law* $y = c\,x^k$ becomes one if both scales are logarithmic. *Exponential growth* $y = c\,b^x$ becomes one if only the scale of $y$ is. Write four functions.

- `line(us, vs)` returns the pair (slope, intercept) of the line for which the sum of the squares of the vertical distances is as small as possible.
- `power_law(xs, ys)` returns $(c, k)$, from the line through the points $(\log x, \log y)$.
- `growth(xs, ys)` returns $(c, b)$, from the line through the points $(x, \log y)$.
- `which(xs, ys)` returns `"power law"` or `"growth"`, whichever line fits the logarithms better.

### Example

The distances are measured in that of the earth, the years in ours. Then the number of transistors on a chip, in thousands, by years since 1971.

```python
distance = [0.387, 0.723, 1, 1.524, 5.203, 9.537, 19.19, 30.07]
year = [0.241, 0.615, 1, 1.881, 11.86, 29.45, 84.02, 164.8]
c, k = power_law(distance, year)
print(which(distance, year), round(c, 3), round(k, 3))
since, transistors = [0, 7, 14, 22, 29, 35], [2.3, 29, 275, 3100, 42_000, 291_000]
c, b = growth(since, transistors)
print(which(since, transistors), round(c, 2), round(b, 3), round(b**2, 2))
```

```text output
power law 1.0 1.5
growth 2.47 1.395 1.95
```

### Rules

- There are at least three points, and not all of the $x$ are equal. All $y$ are larger than 0.
- For `power_law`, all $x$ are larger than 0. `which` may be called with an $x$ of 0 or less, and then only growth is possible.
- "Fits better" means: the sum of the squares of the vertical distances from the line is smaller, both times measured in $\log y$.
- Results are compared with a relative error of $10^{-6}$. Write the line yourself, without a function that fits data.

### Hints

<details>
<summary>Hint 1: the best line</summary>

It goes through the point of the two means. Measure all points from there. Then only the slope is unknown: which one makes $\sum (v_i - s\,u_i)^2$ smallest?

</details>

<details>
<summary>Hint 2: from the line back to the law</summary>

If $\log y = k \log x + d$, what is $y$? And what is $y$ if $\log y = s\,x + d$?

</details>

## Theory

### What the logarithm does to a law

Take the logarithm on both sides:

$$y = c\,x^k \;\Rightarrow\; \log y = \log c + k \log x, \qquad y = c\,b^x \;\Rightarrow\; \log y = \log c + (\log b)\, x$$

On the left, $\log y$ is a linear function of $\log x$, and the exponent is the slope. On the right it is a linear function of $x$. This is due to the two laws $\log(uv) = \log u + \log v$ and $\log(u^k) = k \log u$.

One can also say it like this. In a power law, multiplying $x$ by 2 multiplies $y$ always by the same number, $2^k$. In exponential growth, *adding* 1 to $x$ multiplies $y$ always by the same number, $b$. On a logarithmic scale, multiplying is moving by a fixed distance.

### The best line

Let $\bar u, \bar v$ be the means. For a fixed slope $s$, the best line goes through $(\bar u, \bar v)$. With $u' = u - \bar u$ and $v' = v - \bar v$, the sum of the squares is

$$\sum (v'_i - s u'_i)^2 = \sum v_i'^2 - 2s \sum u'_i v'_i + s^2 \sum u_i'^2$$

This is a parabola in $s$, with the lowest point at $s = \dfrac{\sum u'_i v'_i}{\sum u_i'^2}$.

## Explanation

The unit does not matter for the exponent. If you measure the distances in kilometers, all $\log x$ are shifted by the same number. The line moves, and its slope stays. So a slope is a safe result even if nobody knows the units.

Kepler's law says that the square of the year is proportional to the cube of the distance: $k = \frac32$. He published it in 1619. Newton derived it from the law of gravity 68 years later.

In the second example, $b^2$ is about 2: the number of transistors doubles every two years. Gordon Moore predicted this in 1975.

The logarithm also changes what counts as a small error. A distance of 0.1 in $\log y$ is a factor of 1.1, for small and for large $y$ alike. On ordinary scales, Neptune alone would decide where the line goes. And beware of short ranges: if $x$ grows by less than a factor of ten, many laws look straight on such paper.

## Afterwards

<details>
<summary>Which laws become straight lines if both scales are logarithmic?</summary>

Power laws, y = c·xᵏ. The slope is the exponent k.

</details>

<details>
<summary>Which laws become straight lines if only the y scale is logarithmic?</summary>

Exponential ones, y = c·bˣ. The slope is log b.

</details>

<details>
<summary>What happens to the exponent of a power law if x is measured in another unit?</summary>

Nothing. Only the factor c changes.

</details>
