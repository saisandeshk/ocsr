---
name: ensembles-extra-trees-random-split
title: Do not look for the best threshold (extra trees)
tags: [ensembles, decision-trees]
difficulty: Advanced
---

## Statement

An [ordinary tree](decision-trees-best-split-minimal-tree) tries every threshold and takes the best. A slightly different sample would give another best one, so much of its care goes into accidents. *Extremely randomized trees*, or extra trees, do not even try. At each node they draw $k$ columns, and for each of them a *single* threshold at random. The best of these $k$ questions is asked. A single such tree is poor. A hundred of them are as good as a forest, and much faster to grow.

- `random_split(X, y, k, rng)` returns `(feature, threshold, gain)`, or `None` if there is nothing to ask. `X` is $(N, D)$, and `y` is $(N,)$. Draw the columns with `rng.choice(D, size=k, replace=False)`. Then go through them in this order: a column whose values are all equal is left out, and for each other one draw the threshold with `rng.uniform(low, high)`, between its smallest and its largest value. Values at most the threshold go left. Of the questions, return the one with the largest gain.
- `extra_tree(X, y, k, rng)` grows a tree in the usual form. A node is a leaf if all labels are the same or if `random_split` returns `None`. A leaf predicts the most frequent label. For any other node, first the left side is grown, then the right one, with the same `rng`.

```text
{"leaf": True, "prediction": 1}

{"leaf": False, "feature": 0, "threshold": 2.5, "left": ..., "right": ...}
```

The starter brings `information_gain(parent, left, right)` along. `vote(trees, X)` asks many trees, and `ordinary_tree(X, y)` grows the usual one, for comparison.

### Example

The label says whether a point lies in a circle, and 15 % of the training labels are wrong. The new rows have the true labels.

```python
rng = np.random.default_rng(0)
X, X_new = rng.uniform(-1, 1, size=(300, 2)), rng.uniform(-1, 1, size=(2000, 2))
y, y_new = ((A**2).sum(axis=1) < 0.6 for A in (X, X_new))
y, y_new = (y ^ (rng.random(300) < 0.15)).astype(int), y_new.astype(int)
print("ordinary", (vote([ordinary_tree(X, y)], X_new) == y_new).mean())
trees = [extra_tree(X, y, k=1, rng=rng) for _ in range(100)]
for count in (1, 10, 100):
    print("extra", count, (vote(trees[:count], X_new) == y_new).mean())
```

```text output
ordinary 0.785
extra 1 0.746
extra 10 0.8555
extra 100 0.8775
```

### Rules

- A question that gains nothing is still a question: if the best gain is 0, it is returned with the gain 0. Of equal gains, the one drawn first wins.
- If two values are neighbors among the floats, rounding can make the threshold equal to `high`, and nobody would go right. Take `low` as the threshold then.
- Among equally frequent labels, a leaf predicts the smallest.
- All randomness comes from `rng`. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: no empty side</summary>

With "at most the threshold goes left", who is certainly on the left if the threshold is at least `low`? And who is certainly on the right if it is below `high`?

</details>

<details>
<summary>Hint 2: when does it end?</summary>

Each question separates at least one row from the others. When all rows of a node are equal in every column that was drawn, `random_split` returns `None`.

</details>

## Theory

### Two kinds of error

The error of a deep tree is mostly [variance](evaluation-bias-variance-tradeoff): it follows its sample too closely. The mean of many trees with the variance $\sigma^2$, of which each two have the correlation $\rho$, has the variance

$$\rho \sigma^2 + \frac{1 - \rho}{M} \sigma^2$$

The second term disappears with many trees. The first one stays, whatever $M$ is. So the trees should agree as little as possible. A [forest](ensembles-bagging) gets there with other rows for each tree. Extra trees get there with random thresholds, and can use all rows.

The price is a little more bias, since each question is worse than it might be. With $k = \sqrt{D}$ out of many columns, the useless ones are mostly avoided all the same, because the best of $k$ random questions is still a choice.

## Explanation

Where an ordinary tree sorts a column and tries $N - 1$ thresholds, an extra tree draws one number. That saves the most expensive part of the work.

A second advantage can be seen if one draws the border of the vote. An ordinary tree puts its thresholds exactly between two training points, and so do the trees of a forest, so the border has large steps. Random thresholds lie anywhere, and the mean of a hundred of them is nearly smooth.

`ExtraTreesClassifier` in scikit-learn does the same, with $k = \sqrt{D}$ as the default. If many columns are pure noise, it falls behind an ordinary forest: with a small $k$, all drawn columns are often useless. The idea of random questions goes even further in the [isolation forest](unsupervised-isolation-forest), which has no labels at all.

## Afterwards

<details>
<summary>What do extra trees do differently from a random forest?</summary>

For each column drawn, they take one random threshold instead of the best one. And each tree usually sees all rows, not a bootstrap sample.

</details>

<details>
<summary>Why is a forest of poor trees better than one good tree?</summary>

The mistakes of the poor trees differ, and cancel in the vote. A single deep tree follows the accidents of its sample.

</details>

<details>
<summary>What limits how good a vote of very many trees can become?</summary>

How much the trees agree with each other. The part of the variance that they share stays, however many there are.

</details>
