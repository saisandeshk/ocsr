---
name: research-catboost-oblivious-leaf
title: The same question on each level (oblivious trees)
tags: [research, trees, performance]
difficulty: Advanced
---

## Statement

An ordinary decision tree asks another question in each branch. The trees of CatBoost ask *one* question on each level, the same in all branches: "Is the area above 60?", then for everybody "Is it older than 20 years?". Such a tree is called *oblivious*, since it forgets what was answered before. It is weaker, and for that it is very fast: the answers are the digits of a binary number, and this number is the leaf.

![A tree with three levels: three questions, and the number of the leaf is made of the answers](plot.svg)

Write two functions. A split is a pair `(feature, threshold)`, and the answer is 1 if the value is *above* the threshold.

- `leaf_numbers(X, splits)` returns the number of the leaf for each row of `X`, $(N, D)$, as whole numbers of shape $(N,)$. The first split gives the lowest digit, with the value 1, the second the one with the value 2, and so on.
- `fit(X, y, depth)` builds a tree for the numbers `y`, $(N,)$, and returns the pair of the list of its splits and the array of its leaf values, $(2^{\text{depth}},)$. The value of a leaf is the mean of its rows, and 0 if it has none. The splits are found one after the other. For each, all features and all their thresholds are tried, and the one stays with which the tree so far has the smallest squared error. The thresholds of a feature are the midpoints between neighbors in its sorted different values.

### Example

Prices of flats, by area, age and floor.

```python
rng = np.random.default_rng(0)
X = np.column_stack([rng.uniform(20, 140, 300), rng.uniform(0, 100, 300),
                     rng.integers(0, 9, 300)])
y = 2.0 * (X[:, 0] > 70) + 1.0 * (X[:, 1] > 40) + rng.normal(0, 0.1, 300)
splits, values = fit(X, y, 2)
print([(f, round(float(t), 1)) for f, t in splits])
print(values.round(2))
flats = np.array([[100, 10, 3], [100, 80, 3], [30, 80, 3]])
print(leaf_numbers(flats, splits), values[leaf_numbers(flats, splits)].round(2))
```

```text output
[(0, 70.0), (1, 40.2)]
[0.01 2.   0.98 2.98]
[1 3 2] [2.   2.98 0.98]
```

### Rules

- Of several splits that are equally good, take the first: the smallest number of the feature, and within it the smallest threshold. Errors that differ by less than $10^{-9}$ of the sum of squares of `y` count as equal.
- At least one feature has two different values. The same split can be found twice.

### Hints

<details>
<summary>Hint 1: digits</summary>

If `answers` has the shape `(N, depth)` with zeros and ones, `answers @ (1, 2, 4, …)` is the number.

</details>

<details>
<summary>Hint 2: judge a split without the errors</summary>

The squared error of a tree with means in its leaves is $\sum y_i^2 - \sum_\ell s_\ell^2 / n_\ell$, with the sum $s_\ell$ and the number $n_\ell$ of the rows in each leaf. `np.bincount(leaves, weights=y)` gives all sums at once. So one looks for the largest $\sum_\ell s_\ell^2 / n_\ell$.

</details>

## Theory

### One split for all branches

In an ordinary tree each branch finds its own best split. Here the split is judged by what it does in *all* leaves together: every leaf of the level is cut in two at the same place. A split that is excellent in one branch and useless in the others loses against one that helps a little everywhere.

This makes the tree weaker, and that is no harm in boosting. There, one wants many weak trees. An oblivious tree with depth 6 has only 6 splits and not 63, so it can learn fewer strange things by heart.

### Why it is fast

An ordinary tree is a chain of jumps: where one looks next depends on the last answer. A processor guesses the way in advance and is wrong half of the time. Here all questions are known before. They are asked for thousands of rows at once, the answers are put together as bits, and the last step is a look into a table. The authors measured their model to be many times faster in use than others of the same quality.

## Explanation

The two splits of the example are the two that were put into the data, although nobody has told the function which columns matter. The floor is not used.

Ties are frequent here: thresholds between which no row lies give the same tree. The rule about the first one makes the result the same on every machine.

The number of the leaf could be made with the first answer as the *highest* digit as well. What counts is that both sides, the one that builds the table and the one that reads it, do it in the same way. Mistakes of this kind survive tests with one split, and with trees that are symmetric.

Real programs do not try all midpoints. They put each feature into at most 254 boxes first, and try only the borders.

## Afterwards

<details>
<summary>What is special about the trees of CatBoost?</summary>

All branches of a level ask the same question. So the leaf is found from the answers, read as a binary number, without any jumps.

</details>

<details>
<summary>Why is it no disadvantage in boosting that such trees are weaker?</summary>

Boosting adds up many weak trees. With one question for each level, a tree has few splits and learns less noise by heart.

</details>
