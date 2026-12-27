---
name: problem-42-time-series-lag-feature
title: What was known at that time?
tags: [time-series, features]
difficulty: Beginner
---

## Statement

You want to predict how much power a city needs, hour by hour. The best clues are the past: the last hour, the same hour yesterday, the same hour a week ago. Such columns are called *lags*. The value with the lag 24 for the hour $t$ is $y_{t-24}$.

Now suppose that the forecast has to be made a day ahead, because the power plants need time. Then the last hour is not known yet when the forecast is made. A model that is trained with the lag 1 has a wonderful score, and it cannot be used.

Write `lag_table(y, lags, ahead=1)`. `y` is a series with $T$ numbers, `lags` a list of whole numbers. Return a table with the shape $(T, \text{len}(\text{lags}))$: in row $t$, column $j$, stands $y_{t - \text{lags}[j]}$, or `nan` if this lies before the beginning. `ahead` says how many steps before $t$ the forecast for $t$ is made. If a lag is smaller than that, its value would not be known: raise a `ValueError`.

### Example

```python
y = np.array([10.0, 11.0, 12.0, 13.0, 14.0])
print(lag_table(y, [1, 3]))
try:
    lag_table(y, [1, 3], ahead=2)
except ValueError:
    print("lag 1 is not known two steps ahead")
```

```text output
[[nan nan]
 [10. nan]
 [11. nan]
 [12. 10.]
 [13. 11.]]
lag 1 is not known two steps ahead
```

### Rules

- `ahead` is at least 1. A lag of 0 or below is never allowed: that would be the answer itself, or the future.
- A lag may be longer than the series. Then its column is all `nan`.
- The table is of the type float, also for a series of integers. `y` is not changed.

### Hints

<details>
<summary>Hint 1: a whole column at once</summary>

The column for the lag $k$ is the series, moved down by $k$ places. Which part of `y` is left, and in which rows does it stand?

</details>

<details>
<summary>Hint 2: when the lag is longer than the series</summary>

`y[:-k]` and `column[k:]` have the same length, also when $k$ is larger than $T$. Try it out: what does Python give in this case?

</details>

## Theory

### The question for every feature

For each column and each row, ask: *at the moment when the prediction is made, did this number exist?* That is all there is to it, and nearly every score that is too good to be true with time series breaks this rule somewhere:

- a lag that is shorter than the forecast is ahead,
- [a mean over the last week](problem-43-rolling-mean) that includes today,
- a column that is filled in later, such as the final number of a day,
- a scaling with the mean of the whole series.

### Which lags help?

Those at which the series resembles itself. For hourly power, these are 24 and 168, a day and a week. A look at the correlation of $y_t$ and $y_{t-k}$ for many $k$ shows them as peaks.

## Explanation

The first rows have no past, and `nan` says so. Most models cannot take `nan`, so one leaves out the first $\max(\text{lags})$ rows in the training. Filling them with 0 would be a lie: the power was not 0.

The check at the beginning costs one line and makes a whole class of mistakes impossible. It is worth more than any test that looks at the score afterwards.

In pandas, it is `s.shift(k)`. A negative `k` moves the future into the present, without any complaint.

## Afterwards

<details>
<summary>You predict 24 hours ahead. Which lags are allowed?</summary>

24 and more. Anything shorter is not known when the forecast is made.

</details>

<details>
<summary>What question do you ask of every feature of a time series?</summary>

Whether its value existed at the moment when the prediction is made.

</details>
