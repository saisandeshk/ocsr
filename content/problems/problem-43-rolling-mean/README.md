---
name: problem-43-rolling-mean
title: The mean of last week, without today
tags: [time-series, features]
difficulty: Intermediate
---

## Statement

"How much did we sell per day in the last week?" is a good feature for a forecast. pandas has a function for it, `rolling(7).mean()`, and it contains a trap: its window ends *with* the present row. For a forecast of today, today's sales would be in the mean, and that is the number you want to predict.

Write `past_mean(y, window)` for a series with $T$ numbers. At place $t$ stands the mean of the `window` values *before* $t$:

$$m_t = \frac1w \sum_{k=1}^{w} y_{t-k}$$

As long as there are fewer than `window` values before $t$, it is `nan`. Do it without adding up each window anew: the number of steps must not grow with the length of the window.

### Example

```python
y = np.array([2.0, 4.0, 6.0, 8.0, 100.0])
print(past_mean(y, 2))
print(past_mean(y, 4))
```

```text output
[nan nan  3.  5.  7.]
[nan nan nan nan  5.]
```

The 100 at the end appears nowhere. It belongs to the mean of the day after.

### Rules

- `window` is at least 1 and may be longer than the series. Then everything is `nan`.
- No loop over the windows, neither in Python nor hidden in a table of all windows.
- The result has the type float and the shape $(T,)$. `y` is not changed.

### Hints

<details>
<summary>Hint 1: the sum of a stretch from two sums</summary>

If you know the sum of the first 10 values and the sum of the first 3, you know the sum of the values from the fourth to the tenth. `np.cumsum` gives all sums from the beginning.

</details>

<details>
<summary>Hint 2: put a 0 in front</summary>

Let $S_t$ be the sum of the first $t$ values, so $S_0 = 0$. Then the sum of the `window` values before $t$ is $S_t - S_{t-w}$, without any special case.

</details>

## Theory

### Why a running sum

Each window differs from the one before in two values: one comes in and one goes out. Whoever adds up each window anew needs $T \cdot w$ additions. With the running sum, there are $T$ additions and $T$ subtractions, for a window of a week as for one of a year.

### What it costs in accuracy

The running sum can become very large, and a difference of two large numbers loses digits. With 64 bits, a sum of $10^{9}$ still has seven digits after the point. That is plenty for sales. For a series over millions of steps with values of very different size, one starts the sum anew from time to time.

There is another trap: a single `nan` in the series makes every sum after it `nan`, and with it all means to the end. Then one needs two running sums, one of the known values and one of their number.

## Explanation

The mean of the past week stands at $t$ and uses the values up to $t - 1$. In pandas, that is `y.shift(1).rolling(7).mean()`: first shift, then roll. Many published notebooks forget the shift. Their scores are too good, and the longer the window, the less one notices it, because today's part is only $1/w$.

If the forecast is made further ahead, the window has to end earlier: with 24 hours ahead, at $t - 24$. See [what was known at that time](problem-42-time-series-lag-feature).

## Afterwards

<details>
<summary>Why is rolling(7).mean() a leak when you predict today's value?</summary>

Its window ends with the present row, so today's value is a seventh of the feature. Shift the series by one step first.

</details>

<details>
<summary>How do you get the sum of any stretch of a series without adding it up?</summary>

From the running sums: the sum of the first b values minus the sum of the first a.

</details>
