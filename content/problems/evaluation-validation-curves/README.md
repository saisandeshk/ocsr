---
name: evaluation-validation-curves
title: The simplest model that is nearly as good
tags: [validation, model-selection, overfitting]
difficulty: Intermediate
---

## Statement

How curved may a curve through your points be? You try polynomials of the degrees 1 to 9 and measure the error of each on rows that were held back. It falls, reaches its lowest point, and rises again. Around the lowest point it is nearly flat, and chance decides which degree comes out lowest. With other rows, it could be another one.

A careful choice takes this into account: among all models that are not clearly worse than the best, take the simplest. "Not clearly" means within one standard error of the best mean.

- `degree_errors(x, y, degrees, folds)` returns the table of errors, `(len(degrees), len(folds))`. `folds` is a list of pairs `(training rows, test rows)` as from [`k_fold_split`](evaluation-splitting-and-resampling). An entry is the mean squared error on the test rows, for the polynomial of this degree that fits the training rows best. `x` and `y` are `(N,)`.
- `simplest_good_one(errors)` takes such a table `(P, K)`, with the simplest model in the first row. It returns the pair `(best, chosen)` of row numbers: the row with the smallest mean, and the first row whose mean is at most

$$\bar{e}_{\text{best}} + \frac{s_{\text{best}}}{\sqrt{K}}$$

Here $\bar e_{\text{best}}$ is the mean of the best row, and $s_{\text{best}}$ the standard deviation of its $K$ errors, with $K - 1$ in the denominator.

### Example

The points come from a parabola with noise. Row 3, the degree 4, has the smallest mean by a hair. The rule takes row 1, the degree 2, which is the truth.

```python
rng = np.random.default_rng(0)
x = rng.uniform(-1, 1, size=60)
y = 1 - 2 * x + 3 * x**2 + rng.normal(0, 0.3, size=60)
rows = rng.permutation(60).reshape(5, 12)
folds = [(np.setdiff1d(np.arange(60), r), r) for r in rows]
errors = degree_errors(x, y, range(1, 7), folds)
print(errors.mean(axis=1).round(3))
print(simplest_good_one(errors))
```

```text output
[0.969 0.094 0.097 0.091 0.097 0.096]
(3, 1)
```

### Rules

- `np.polyfit` and `np.polyval` are allowed.
- If several rows have the same smallest mean, the first is the best one. Both results are plain `int`s.

### Hints

<details>
<summary>Hint 1: two loops are fine</summary>

There is a model for each degree and each fold. Which rows does it see when it is fitted, and which when it is measured?

</details>

<details>
<summary>Hint 2: how sure is a mean</summary>

The standard deviation says how far single errors lie apart. A mean of $K$ of them is more certain than each one. By which factor?

</details>

<details>
<summary>Hint 3: the first one that is good enough</summary>

You have a truth value for each row. What does `argmax` return for an array of truth values?

</details>

## Explanation

With the seeds 0 to 199 in the example, the smallest mean finds the true degree 136 times, and the rule 194 times.

The table keeps the error of each fold, and not only the mean, because the spread is needed for the limit. A program that only stores means can no longer say how much they are worth.

The best row always fulfills its own condition, so the choice is never a more complex model than the best one. How far the choice moves toward simple depends on the noise: if the folds agree, the limit is tight, and the rule picks the best model itself.

Why prefer the simple one? If two models are equally good as far as you can tell, the complex one has more ways to go wrong on rows that are unlike the ones you have. At the edge of the data, high degrees shoot up or down.

"Simplest first" is your job and not the program's. For a penalty, the strongest one is the simplest model. For [neighbors](problem-57-knn-classification), it is the largest $k$.

The error on the training rows is no help here. It falls with each degree, since every parabola is also a cubic with a zero in front.

The rule is known as the one-standard-error rule. R's `glmnet` reports both choices, `lambda.min` and `lambda.1se`. The smallest mean itself is a little too good to be true: it was [picked because it was small](evaluation-nested-cross-validation).

## Afterwards

<details>
<summary>What does the one-standard-error rule say?</summary>

Take the simplest model whose mean error is at most one standard error above the smallest one.

</details>

<details>
<summary>Why not take the model with the smallest validation error?</summary>

Near the lowest point, the differences are smaller than the noise. Chance decides which model comes out lowest.

</details>

<details>
<summary>What does the training error do when the model gets more complex, and the validation error?</summary>

The training error keeps falling. The validation error falls, reaches a lowest point, and rises again.

</details>
