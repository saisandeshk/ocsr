---
name: math-feature-engineering
title: Eleven at night is next to midnight (features on a circle)
tags: [data-preparation, features]
difficulty: Intermediate
---

## Statement

How many bicycles are rented at which hour? The hour is a number from 0 to 23, and one gives it to the model as it is. For a linear model, 23 is then as far from 0 as it can be, and 12 lies in the middle of both. It can only learn that more or fewer are rented the later it is. But a day is a circle.

So one puts the hours onto a circle, as on the face of a clock, and gives the model the two coordinates:

$$\left(\cos \frac{2\pi t}{P},\ \sin \frac{2\pi t}{P}\right)$$

$P$ is the period: 24 for hours, 7 for days of the week.

![Rentals at each hour, with the line that the plain hour allows and the curve from the circle](plot.svg)

Write two functions.

- `on_circle(t, period)` returns the two columns for the values `t`, $(N,)$, as an array of shape $(N, 2)$: first the cosine, then the sine.
- `explained(X, y)` returns how much of `y`, $(N,)$, a linear model can explain with the columns of `X`, $(N, D)$: fit weights and a constant with least squares, and return $1 - \frac{\sum (y - \hat y)^2}{\sum (y - \bar y)^2}$.

### Example

```python
rng = np.random.default_rng(0)
hour = rng.integers(0, 24, 500).astype(float)
rentals = 100 + 60 * np.cos((hour - 17) / 24 * 2 * np.pi) + rng.normal(0, 15, 500)

clock = on_circle(hour, 24)
print("hour:  ", round(explained(hour[:, None], rentals), 3))
print("circle:", round(explained(clock, rentals), 3))
places = on_circle(np.array([23.0, 0.0, 12.0]), 24)
print("from 23 to 0:", np.linalg.norm(places[0] - places[1]).round(2),
      " from 23 to 12:", np.linalg.norm(places[0] - places[2]).round(2))
```

```text output
hour:   0.51
circle: 0.881
from 23 to 0: 0.26  from 23 to 12: 1.98
```

### Rules

- `t` can be negative or larger than the period: 25 o'clock is 1 o'clock.
- The columns of `X` can depend on each other. A constant column in `X` does no harm.
- `y` has at least two different values.

### Hints

<details>
<summary>Hint 1: the constant</summary>

A column of ones beside `X` gets the constant as its weight. `np.column_stack` puts columns next to each other.

</details>

<details>
<summary>Hint 2: least squares</summary>

`np.linalg.lstsq(A, y, rcond=None)[0]` returns the weights, also if some columns depend on each other.

</details>

## Theory

### Why both, cosine and sine?

With the sine alone, 3 o'clock and 9 o'clock in the morning would have the same value, since it is 0.71 at both. Only both together name each hour. And there is another reason: with weights $a$ and $b$, a linear model can form

$$a \cos \theta + b \sin \theta = r \cos(\theta - \varphi)$$

a wave with any height $r$ and any time $\varphi$ of its top. So the model finds out by itself that most are rented at five in the afternoon.

### More than one wave

On working days there are two tops, one in the morning and one in the evening. One wave cannot follow that. Then one adds the circle with half the period, `on_circle(t, 12)`, then one with a third, and so on. This is the beginning of a Fourier series.

## Explanation

The hour as 24 separate columns, one for each, can follow any shape as well. But it needs 23 weights in place of 2, and it knows nothing about neighbors: what it learns about 16 o'clock says nothing about 17 o'clock. With much data that is fine, with little it is not.

A tree does not need the circle. It cuts the hours into pieces wherever it wants, only never across midnight.

This is what features are for. The model is linear, and stays so. What was changed is the space in which it works, and that was done by somebody who knew that days repeat. The same thought gives the distance from the center when things happen in rings, and the price per square meter when the price and the area alone say little.

Positions in a transformer are written with the same waves, with many periods at once.

## Afterwards

<details>
<summary>How do you give a model the hour of the day so that 23 and 0 are neighbors?</summary>

As a point on a circle: cosine and sine of the hour, with 24 hours for a full turn.

</details>

<details>
<summary>Why does one need both the cosine and the sine?</summary>

One of them alone gives two different hours the same value. With both, a linear model can also place the top of the wave at any hour.

</details>
