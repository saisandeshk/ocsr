---
name: evaluation-regression-mape
title: Percentages reward those who guess low (MAPE)
tags: [evaluation, regression, statistics]
difficulty: Intermediate
---

## Statement

"The forecast is off by 12 % on average." Everybody understands that, so sales forecasts are judged by the *mean absolute percentage error*:

$$\text{MAPE} = \frac{100}{N} \sum_{n=1}^{N} \frac{\lvert y_n - \hat{y}_n \rvert}{y_n}$$

There is a catch. Whoever guesses too low is wrong by 100 % at most, since nobody forecasts less than 0. Whoever guesses too high can be wrong by 1,000 %. So a model that is trained or chosen by this number learns to guess low. How low, you will see with the simplest forecast there is: the same number every day.

- `mape(y_true, y_pred)` returns the MAPE in percent, as a `float`. Both are $(N,)$.
- `best_constant(y)` returns the number $c$ for which the forecast "always $c$" has the smallest MAPE, as a `float`. It is one of the values in `y`. Give each value the weight $1 / y_n$ and go through them from the smallest to the largest. The answer is the first value at which the weights so far add up to at least half of all weights.

### Example

Five days, on four of which 10 to 13 pieces are sold, and on one only 2. The best forecast by MAPE is 2.

```python
y = np.array([10.0, 13.0, 2.0, 11.0, 12.0])
for c in (y.mean(), np.median(y), best_constant(y)):
    print(c, round(mape(y, np.full(5, c)), 1), "%", "sum of the forecasts", 5 * c)
```

```text output
9.6 88.6 % sum of the forecasts 48.0
11.0 96.7 % sum of the forecasts 55.0
2.0 66.0 % sum of the forecasts 10.0
```

In fact 48 pieces were sold.

### Rules

- If a true value is 0 or below, raise a `ValueError` in both functions: a percentage of 0 does not exist.
- If the two arrays of `mape` have different shapes, raise a `ValueError` as well.
- Two sums of weights count as equal if they differ by at most `1e-12` times the total.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: it is a median</summary>

Every row has the loss $w_n \lvert y_n - c \rvert$ with $w_n = 1/y_n$. Without weights, the best $c$ would be the median: half of the rows lie on each side. With weights, half of the *weight* does.

</details>

<details>
<summary>Hint 2: running sums</summary>

Sort the values, compute their weights, and take `np.cumsum`. At which place does it reach half of the total for the first time?

</details>

## Theory

### Why the weighted median is best

Move $c$ up a little. Each value below $c$ gets a larger loss, by its weight times the step, and each value above a smaller one. So the sum falls as long as the weight above is larger than the weight below. It is smallest where both are in balance.

The weight is $1/y$. The day with 2 pieces weighs as much as six days with 12. It wins alone against the four others: 0.5 against 0.35.

### What a model learns

A model that minimizes the MAPE does the same for each input: it predicts the weighted median of what can happen. The more the outcomes scatter, the farther this lies below the ordinary median. The forecast is too low most where one knows least.

## Explanation

The forecast "always 2" has a MAPE of 66 % and beats the median with its 97 %. A warehouse that follows it is empty by nine in the morning.

If somebody insists on a percentage, divide the sums and not the rows: $\sum \lvert y_n - \hat{y}_n \rvert \,/ \sum y_n$. This is the mean absolute error in a unit that everybody understands, its best constant is the ordinary median, and a day with 0 sales is no problem. It is called WAPE.

There is also a "symmetric" version that divides by the mean of truth and forecast. It is no better. It is limited to 200 % for forecasts that are too high, and now it prefers those that are too *high*.

`mean_absolute_percentage_error` in scikit-learn returns a fraction and not a percentage, and for a true value of 0 it divides by a tiny number. The result is then something like $10^{15}$, without an error.

## Afterwards

<details>
<summary>Why does a model that is judged by MAPE guess too low?</summary>

An error downward is at most 100 %, one upward has no limit. Rows with small true values also weigh the most.

</details>

<details>
<summary>Which percentage does not have this fault?</summary>

The sum of the absolute errors divided by the sum of the true values. It is the mean absolute error in another unit.

</details>

<details>
<summary>What happens to the MAPE when a true value is 0?</summary>

It does not exist. Libraries that return a number all the same return a huge one.

</details>
