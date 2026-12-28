---
name: feature-selection-forward-selection
title: One column at a time, and the best pair is missed (forward selection)
tags: [feature-selection, regression]
difficulty: Intermediate
---

## Statement

Thirty columns, and you want a model with three of them. To try all sets of three means 4,060 fits, and with ten of a hundred it is hopeless. *Forward selection* is greedy instead. It starts with nothing, tries every column as the next one, keeps the one that improves the fit the most, and repeats. That is quick, and often good. You will also see how it goes wrong, in two ways.

How good a set of columns is, says $R^2$ of the ordinary linear fit with a constant: the share of the variance of $y$ that is explained.

- `r_squared(X, y)` returns $R^2$ of the best fit $\hat y = Xw + b$, computed on the same rows, as a `float`. `X` is $(N, D)$, where $D$ can be 0, and `y` is $(N,)$.
- `forward_selection(X, y, k)` returns the numbers of the $k$ chosen columns, in the order in which they were chosen, as a list of `int`.
- `best_subset(X, y, k)` tries *all* sets of $k$ columns and returns the best one, in ascending order, as a list.

### Example

`y` is exactly the sum of columns 0 and 1. Column 2 is this sum with noise, so alone it is the best. Greedy takes it, and needs all three columns to repair that. Then a table in which nothing is connected with anything.

```python
rng = np.random.default_rng(0)
a, b, noise = rng.normal(size=(3, 200))
X, y = np.column_stack([a, b, a + b + 0.5 * noise, rng.normal(size=200)]), a + b
chosen = forward_selection(X, y, 3)
print(chosen, [round(r_squared(X[:, chosen[:n]], y), 3) for n in (1, 2, 3)])
pair = best_subset(X, y, 2)
print(pair, round(r_squared(X[:, pair], y), 3))

X, y = rng.normal(size=(50, 200)), rng.normal(size=50)
print(round(r_squared(X[:, forward_selection(X, y, 10)], y), 2))
```

```text output
[2, 1, 0] [0.888, 0.9, 1.0]
[0, 1] 1.0
0.74
```

### Rules

- Of several equally good columns, the one with the smallest number is taken, and of equally good sets the first in the order of `itertools.combinations`. A later one only wins if its $R^2$ is larger by more than `1e-12`.
- `y` is not constant. Columns can depend on each other, so use a fit that can cope with it, such as `np.linalg.lstsq`.
- $1 \le k \le D$. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a fit with a constant</summary>

Put a column of ones in front of `X`. What is $R^2$ if there is no other column?

</details>

<details>
<summary>Hint 2: the next column</summary>

`X[:, chosen + [j]]` picks the columns chosen so far and one more. Which $j$ may still be tried?

</details>

## Theory

### Why greedy misses the pair

Columns 0 and 1 each explain about a half of `y`, and only together all of it. Column 2 explains nine tenths alone. The first step must choose without knowing the second one, and it takes column 2. Afterwards nothing is ever taken back.

The opposite can also happen. Two columns that are each useless alone can be perfect together: if both contain the same large disturbance, their difference is free of it. Greedy sees no reason to take the first of them.

### Why noise looks good

Each of 200 random columns has some accidental correlation with `y`. The best of 200 has a large one. The next best one for what is left is again the best of 199. With 50 rows and ten steps of this kind, 74 % of a pure accident is "explained". Ten columns that were fixed *beforehand* would reach about 20 %.

## Explanation

The second example is the more dangerous one, because nothing on the screen looks wrong. To notice it, one needs rows that were not used for the choice. And it is a common mistake to choose the columns with all rows first and to test the model with cross-validation afterwards: the choice has seen the test rows, and the result is far [too good to be true](math-data-leakage). The selection belongs *inside* each fold. `SequentialFeatureSelector` in scikit-learn chooses by the score on rows that were held back, for this reason.

The other direction, starting with all columns and throwing out the most useless one each time, finds the pair of the first example. It needs more rows than columns to begin with.

The [lasso](problem-53-lasso-soft-threshold) replaces the yes-or-no decisions by a penalty. [Orthogonal matching pursuit](feature-selection-orthogonal-matching-pursuit) is a faster relative of this page: it looks at the correlation with what is left, and fits only once in each step.

## Afterwards

<details>
<summary>Why can forward selection miss the best pair of columns?</summary>

It takes the best single column first and never gives it back. Two columns that are perfect only together may each look worse than a third one.

</details>

<details>
<summary>Ten of 200 columns were selected and explain 74 % of the target. What do you ask?</summary>

On which rows. If the same rows were used for the selection, pure noise can reach that.

</details>

<details>
<summary>Where does the selection of columns belong in a cross-validation?</summary>

Into each fold, on its training rows only. Otherwise the test rows have taken part in the choice.

</details>
