---
name: math-feature-scaling
title: Three ways to make columns comparable
tags: [machine-learning, preprocessing, statistics]
difficulty: Beginner
---

## Statement

To bring a column to a common size, you always do the same: subtract something and divide by something. The three usual ways differ only in what they take for the two.

| `how` | subtract (the shift) | divide by (the width) |
| --- | --- | --- |
| `"standard"` | the mean | the standard deviation |
| `"minmax"` | the smallest value | the largest minus the smallest |
| `"robust"` | the median | the third quartile minus the first |

Write two functions.

`learn_scale(X, how="standard")` returns the pair `(shift, width)` for a table $(N, D)$, both $(D,)$.

`apply_scale(X, shift, width)` returns `(X - shift) / width`.

### Example

One income is a thousand times larger than the others. The first two ways press all the others together. The third leaves them apart.

```python
income = np.array([[20.0], [30.0], [40.0], [50.0], [40000.0]])
for how in ("standard", "minmax", "robust"):
    print(how, apply_scale(income, *learn_scale(income, how))[:4, 0].round(4))
```

```text output
standard [-0.5009 -0.5003 -0.4997 -0.4991]
minmax [0.     0.0003 0.0005 0.0008]
robust [-1.  -0.5  0.   0.5]
```

### Rules

- A width of 0 becomes 1, so that nothing is ever divided by 0. This also holds for a column of ten times 0.1, whose standard deviation a computer may give as $10^{-17}$.
- Quartiles are those of `np.percentile`. The standard deviation divides by $N$.
- An unknown `how` raises a `ValueError`.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: one place for the width of 0</summary>

All three ways can have a width of 0. Work out shift and width first, and look at the width once, at the end.

</details>

<details>
<summary>Hint 2: two quartiles at once</summary>

`np.percentile(X, [25, 75], axis=0)` returns both, in an array with two rows.

</details>

## Theory

### Which one to take

*Standard* is the usual choice. It suits columns whose values lie around a middle, and models trained by gradient descent.

*Minmax* gives numbers between 0 and 1, as one wants them for pixels, or where a limit has a meaning. A single extreme value decides everything.

*Robust* takes numbers that an outlier cannot move. The outlier itself stays far outside, and the others can be told apart.

If a column runs over several powers of ten, such as incomes, sizes of cities or numbers of clicks, none of the three is the real answer. Take the logarithm first, `np.log1p(x)`. Then twice as much is always the same distance.

### Two steps, two functions

Learning and applying are separate, because they see different rows. The two numbers are learned from the training rows and kept. New rows are scaled with the kept numbers, also a single one, for which no mean could be learned at all.

## Explanation

The table of the three ways has become a `match` or three `if`s, and what they have in common, the width of 0 and the arithmetic, stands there once.

`(X - shift) / width` works for tables and for a single row, since $(D,)$ lines up with the last axis in both cases.

Asking for `width > 0` is not fully safe for the standard deviation of equal values such as 0.1, which can come out as $10^{-17}$. Comparing the largest with the smallest value is, as in the [scaling without a leak](evaluation-standard-scaler-no-leakage).

In scikit-learn, the three are `StandardScaler`, `MinMaxScaler` and `RobustScaler`.

## Afterwards

<details>
<summary>What do all common ways of scaling a column have in common?</summary>

They subtract a shift and divide by a width. They differ in what they take for the two.

</details>

<details>
<summary>A column has a few extreme values. Which scaling do you take, and why?</summary>

The one with the median and the quartiles, since outliers do not move these. For values over several powers of ten, take the logarithm first.

</details>
