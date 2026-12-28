---
name: linear-regression-l1-loss-mae
title: A line that one wrong row cannot move (absolute error)
tags: [machine-learning, linear-regression, loss, outliers]
difficulty: Intermediate
---

## Statement

Eight measurements lie on a line, and in one of them somebody forgot the decimal point: 150 instead of 15. The squared error of this row is huge, and the line with the smallest mean *squared* error bends toward it until all other rows are wrong. The mean *absolute* error, or L1 loss, counts a miss of 100 as a hundred misses of 1, and not as ten thousand:

$$\text{MAE} = \frac{1}{N} \sum_{n=1}^{N} \lvert \hat{y}_n - y_n \rvert$$

There is no formula for the line with the smallest MAE. But there is a fact that is as good: among the best lines, there is always one that goes *exactly through two of the points*. So you can try them all.

- `l1_loss(input, target)` returns the mean absolute error as a `float`. `input` holds the predictions, and both arrays have the same shape, whatever it is.
- `l1_line(x, y)` returns the pair `(slope, intercept)` of a line with the smallest MAE, as floats. `x` and `y` have the shape $(N,)$.

### Example

The points lie near $y = 2x + 1$, and the last one is wrong. `np.polyfit` finds the line with the smallest squared error.

```python
x = np.arange(8.0)
y = np.array([1.1, 2.8, 5.0, 7.2, 8.9, 11.1, 12.9, 15.0])
for last in (15.0, 150.0, 1500.0):
    y[7] = last
    print(last, np.polyfit(x, y, 1).round(2), np.round(l1_line(x, y), 2))
```

```text output
15.0 [2.   1.01] [2. 1.]
150.0 [ 13.25 -21.49] [2.03 0.93]
1500.0 [ 125.75 -246.49] [2.03 0.93]
```

### Rules

- `x` holds at least two different values. Two points with the same `x` give no line, and such a pair is left out.
- If several lines have the same smallest error, any of them is right.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: all pairs</summary>

`itertools.combinations(range(len(x)), 2)` gives each pair of row numbers once. What are the slope and the intercept of the line through two points?

</details>

<details>
<summary>Hint 2: keep the best</summary>

For each line, compute the predictions for *all* points and their `l1_loss`. Remember the line with the smallest loss so far. Which loss should the search begin with?

</details>

## Theory

### Why a best line goes through two points

Take any line that misses all points, and shift it up a little. For each point above it, the miss shrinks by the shift, and for each point below, it grows by the same amount. So the loss changes by (points below) minus (points above), times the shift. If that is negative or 0, go on up; if it is positive, go down instead. The loss does not grow on the way, and nothing changes until the line touches a point.

Now hold the line at this point and turn it. The same argument holds: in one of the two directions the loss does not grow, until the line touches a second point. So for each line there is one through two points that is at least as good.

### Why distance does not count

The slope of $\lvert r \rvert$ is $-1$ or $1$, for a miss of 1 as well as for a miss of 1000. Each point pulls at the line with the same force, and only its side matters. For the squared error the pull is $2r$, and grows with the miss. That is why the last line of the example is the same for 150 and for 1500.

## Explanation

The search looks at $N(N-1)/2$ lines and at $N$ points for each. That is fine for a hundred rows. For more, one writes the problem as a linear program, which is what `QuantileRegressor` in scikit-learn does. It has the same corners: the best answers sit where two points are met.

The protection has a hole. It holds against a wrong $y$, and not against a wrong $x$. Change the last `x` from 7 to 700, and both lines end up nearly flat. A point so far out acts like a long lever: a small turn of the line moves it a lot, so the line goes through this point, whatever the others say. Look at the inputs before you trust any loss.

For a single number instead of a line, the best answer is the [median](evaluation-mean-regressor-baseline). A network with an L1 loss learns to predict the median as well, and not the mean. If the targets are skewed, as prices are, its predictions add up to too little.

In PyTorch it is `torch.nn.functional.l1_loss`. Its slope is $\pm 1$ even next to the target, so the training trembles around it at the end. The [Huber loss](linear-regression-huber-loss) mends that.

## Afterwards

<details>
<summary>Why does a wrong value of 1500 move the line with the smallest absolute error no further than one of 150?</summary>

Each point pulls with the same force, however far away it is. Only the side on which it lies counts.

</details>

<details>
<summary>Against which kind of wrong row does the absolute error not protect?</summary>

Against a wrong $x$ far outside. Such a point has a long lever, and the line goes through it.

</details>

<details>
<summary>What does a model learn to predict with the squared error, and what with the absolute error?</summary>

The mean with the squared error, the median with the absolute one.

</details>
