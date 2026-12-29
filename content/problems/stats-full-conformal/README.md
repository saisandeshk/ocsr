---
name: stats-full-conformal
title: 18 of 20, whatever the data look like (full conformal prediction)
tags: [statistics, uncertainty, regression]
difficulty: Mastery
---

## Statement

A model says 42. How far can the truth be from that? The formulas of the textbooks answer this for errors with a normal distribution and a model of the right form, and both are rare. *Conformal prediction* needs neither. It uses one fact: if a new row comes from the same source as the $n$ rows that you have, its error is equally likely to have any rank among all $n + 1$ errors.

The usual way puts some rows aside to measure errors on them. With 19 rows you cannot afford that. The full method uses every row for everything. To find out whether a value $z$ is plausible for the new row, add the row with $z$ as its target, fit the model to all $n + 1$ rows, and look at the errors. If the error of the new row is among the $k$ smallest, $z$ belongs to the *prediction set*, with

$$k = \lceil (n + 1)(1 - \alpha) \rceil$$

where $\alpha$ is the share of misses that you allow. There are infinitely many $z$ to try. For ridge regression you need not try them. The weights are $w = (X^\top X + \lambda I)^{-1} X^\top y$, so the error of each row is a straight line in $z$.

Write three functions. `X` is `(n, d)`, `y` is `(n,)` and `x_new` is `(d,)`.

- `radius(errors, alpha)` is the usual way: the $k$-th smallest of $n$ absolute errors that were measured on rows put aside, or infinity if $k > n$.
- `error_lines(X, y, x_new, lam)` returns two arrays `a` and `b`, `(n + 1,)`. If the new row, which is the last one, has the target $z$, then $y_i - x_i^\top w$ is $a_i + b_i z$.
- `prediction_set(X, y, x_new, lam, alpha)` returns all $z$ that belong to the set, as a list of pairs `(low, high)` in ascending order.

### Example

The data follow a curve with wild errors, and the model is a straight line. So the model is wrong. Then each of the 20 rows plays the new one, and the other 19 have to predict it.

```python
rng = np.random.default_rng(1)
x = rng.uniform(0, 3, 20)
X = np.stack([np.ones(20), x], axis=1)
y = x**2 + rng.standard_cauchy(20)

print(prediction_set(X, y, np.array([1.0, 1.5]), lam=0.1, alpha=0.1))
for alpha in (0.1, 0.2, 0.5):
    covered = 0
    for i in range(20):
        rest = np.arange(20) != i
        found = prediction_set(X[rest], y[rest], X[i], 0.1, alpha)
        covered += any(low <= y[i] <= high for low, high in found)
    print(alpha, covered)
```

```text output
[(-7.836442843, 9.818350901)]
0.1 18
0.2 16
0.5 10
```

### Rules

- $k$ is computed with floating-point numbers, so take `math.ceil((n + 1) * (1 - alpha) - 1e-9)`.
- $z$ belongs to the set if fewer than $k$ of the first $n$ rows have an absolute error that is *smaller* than that of the new row.
- The pairs do not overlap and do not touch. Usually there is one. `low` can be `-inf` and `high` can be `inf`. If every $z$ belongs to the set, it is `[(-inf, inf)]`. The numbers are floats, and an error of $10^{-6}$ does not matter. Single points without a neighborhood in the set can be left out.
- `lam` is larger than 0. The model has no constant of its own. Whoever wants one puts a column of ones into `X`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the errors as a matrix times the targets</summary>

With all $n+1$ rows in the matrix $\tilde X$, the predictions are $H \tilde y$ with $H = \tilde X (\tilde X^\top \tilde X + \lambda I)^{-1} \tilde X^\top$. So the errors are $(I - H) \tilde y$. Only the last entry of $\tilde y$ contains $z$. Which column of the matrix does it meet?

</details>

<details>
<summary>Hint 2: where can the answer change?</summary>

Whether row $i$ has a smaller error than the new row can only change where $|a_i + b_i z| = |a_{new} + b_{new} z|$. How many such $z$ are there for each $i$? Between two neighboring ones nothing changes, so one test in each gap is enough.

</details>

<details>
<summary>Hint 3: rounding</summary>

Two of these places can be the same up to the last digit, for instance if a row occurs twice. A test in such a tiny gap means nothing. Round the places to 9 digits first, and throw away what is there twice.

</details>

## Theory

### Why it is always exactly k

Take any $n + 1$ rows, and let each of them play the new one. When row $j$ plays, and we ask whether its true target belongs to the set, the model is fitted to all $n + 1$ rows with their true targets. That is the same fit for every $j$. So there is one list of $n + 1$ errors, and row $j$ is covered if its error is among the $k$ smallest. If all errors are different, this is true for exactly $k$ rows.

Nothing was assumed about the data, or about the model. The only property that was used is that the fit does not depend on the order of the rows.

### From this to a promise

If the rows come from one source, independently or at least in random order, then each of the $n + 1$ is equally likely to be the one that comes last. So the new row is covered with probability $k / (n+1) \ge 1 - \alpha$. The probability is over everything: the rows that you have, and the new one.

## Explanation

A bad model does not lead to a false set. It leads to a wide one. This separates two things that are often mixed: the promise comes from the ranks, and the width from the quality of the model.

The promise is an average over all new rows. For rows of a special kind it can be broken: at the ends of the curve the straight line is far off, and there the set misses more often than in the middle.

It also breaks if the new rows come from elsewhere, or if the method depends on the order, like a model that forgets old rows.

For most models the errors are no straight lines in $z$, and the full method would need a new fit for each $z$. That is why the usual way with rows put aside is the most common one. It fits once, and has the same promise. With `radius`, the interval is the prediction plus and minus this number. The price is paid in rows: the model learns from fewer of them, and the radius comes from few errors.

With $n = 9$ rows and $\alpha = 0.05$, $k$ is 10, and every $z$ belongs to the set. That is no failure. Nine rows cannot support a statement that is right 19 times out of 20 without further assumptions, and the method says so.

## Afterwards

<details>
<summary>What does conformal prediction assume about the model and the errors?</summary>

Nothing about either. It assumes that the new row is one of many from the same source, so that its error is equally likely to have any rank.

</details>

<details>
<summary>What does a bad model do to a conformal prediction set?</summary>

It makes the set wide. The share of new rows that are covered stays the same.

</details>

<details>
<summary>Does a promise of 90 % hold for each kind of row?</summary>

No. It holds on average over all rows. Some groups can be covered much less often, if others are covered more often.

</details>
