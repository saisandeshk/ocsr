---
name: ensembles-error-ambiguity-decomposition
title: Why a worse model can help (error and disagreement)
tags: [ensembles, statistics, regression]
difficulty: Intermediate
---

## Statement

Your best model has an error of 1. A colleague has one with an error of 1.5. Throw it away? Not before you have looked how much the two *disagree*. For models that predict numbers, there is an exact equation. Let $f_m(x)$ be the predictions, and $\bar f$ their mean with weights $s_m$ that add up to 1. Then, with the squared error,

$$\underbrace{(\bar f - y)^2}_{\text{error of the team}} = \underbrace{\sum_m s_m (f_m - y)^2}_{\text{mean error of the members}} - \underbrace{\sum_m s_m (f_m - \bar f)^2}_{\text{ambiguity}}$$

The ambiguity says how far the members are apart, and it is never negative. So the team is never worse than its *average* member, and the more they disagree, the better.

- `ambiguity_decomposition(predictions, target, shares=None)` returns the three numbers `(team_error, mean_error, ambiguity)`, each the mean over all rows, as floats. `predictions` is $(M, N)$, `target` is $(N,)$, and `shares` is $(M,)$. Without `shares`, all members count the same.
- `best_share(a, b, target)` is for two models. The team is $(1 - s) \cdot a + s \cdot b$. Return the $s$ between 0 and 1 for which the error of the team is smallest, as a `float`. All arrays are $(N,)$.

### Example

The second model has an error that is half as large again. The best team gives it 40 % of the say.

```python
rng = np.random.default_rng(0)
y = rng.normal(size=10_000)
a, b = y + rng.normal(size=10_000), y + np.sqrt(1.5) * rng.normal(size=10_000)
twin = a + 0.5 * rng.normal(size=10_000)
for other in (b, twin):
    s = best_share(a, other, y)
    both = np.array([a, other])
    numbers = ambiguity_decomposition(both, y, np.array([1 - s, s]))
    print(round(np.mean((other - y) ** 2), 2), round(s, 2), np.round(numbers, 2))
```

```text output
1.5 0.4 [0.59 1.19 0.6 ]
1.24 0.01 [0.99 0.99 0.  ]
```

The twin is better than the second model, and useless: it knows nothing that the first one does not know.

### Rules

- `best_share` needs no search. If both models say the same for every row, return 0.
- The three numbers come from three separate computations. Do not get one from the other two, so that the equation can be checked.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the mean with shares</summary>

`shares @ predictions` is the prediction of the team for each row. The same product adds up squared errors over the members.

</details>

<details>
<summary>Hint 2: the best share is a parabola's lowest point</summary>

Write the team as $a + s\,(b - a)$. Its error is a square in $s$. Where is the slope 0? Then think of what to do if that lies outside of the range from 0 to 1.

</details>

## Theory

### Why the equation holds

For one row, the members' errors are $f_m - y$. Split each into the part that the team shares and the part that is its own: $f_m - y = (\bar f - y) + (f_m - \bar f)$. Square it and take the weighted mean. The mixed term is $2 (\bar f - y) \sum_m s_m (f_m - \bar f)$, and this sum is 0, because $\bar f$ is the weighted mean. What is left is

$$\sum_m s_m (f_m - y)^2 = (\bar f - y)^2 + \sum_m s_m (f_m - \bar f)^2$$

Note that $y$ is not in the ambiguity. How much the members disagree can be measured on rows *without labels*.

### Two models

With $d$ as the mean of $(a - b)^2$ and the errors $E_a$ and $E_b$, the error of the team is $(1 - s) E_a + s E_b - s(1 - s)\, d$. Its lowest point is at

$$s = \frac{1}{2} + \frac{E_a - E_b}{2d}$$

This is above 0 as long as $E_b < E_a + d$. So a worse model helps whenever its error is larger by *less than the disagreement*.

## Explanation

Two models with the errors 1 and 1.5 that err independently make a team with the error 0.6. Two copies of the best make one with the error 1. That is why winning teams in competitions mix boosted trees, networks and nearest neighbors, and not ten versions of the best one.

The equation also shows the price. To make the members disagree, one has to disturb them: with [other rows](ensembles-bagging), other columns or [random thresholds](ensembles-extra-trees-random-split). Each disturbance makes the single member worse. It pays as long as the disagreement grows by more than the mean error.

All this is for numbers and the squared error. For classes and votes there is no such equation, and a team can be [worse than each of its members](ensemble-q-statistic).

The share must be computed on rows that the models have not seen. On its training rows, the model that has learned by heart gets everything.

## Afterwards

<details>
<summary>What is the error of an averaged team made of, for the squared error?</summary>

The mean error of the members, minus how far they are apart from the team on average.

</details>

<details>
<summary>When does a worse model improve a team of two?</summary>

When its error is larger by less than the mean squared difference between the two models.

</details>

<details>
<summary>What do you need labels for, and what not?</summary>

The errors need them. The disagreement can be measured on any rows.

</details>
