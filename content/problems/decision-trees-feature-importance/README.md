---
name: decision-trees-feature-importance
title: The noise that looks important (impurity importance)
tags: [decision-trees, interpretability]
difficulty: Intermediate
---

## Statement

Which columns did a tree find useful? The usual answer adds up what each column has achieved. Every question in the tree makes its rows less mixed, by its [gain](decision-trees-information-gain). A question high up concerns many rows, and one far down only a few, so each gain is multiplied by the share of all rows that come by there:

$$I_f = \sum_{\text{questions about } f} \frac{\text{rows at this node}}{N} \cdot \text{gain}$$

In the end, all $I_f$ are divided by their sum. This is what `feature_importances_` in scikit-learn contains, and countless reports quote it. You will build it, and then see how a column of random numbers beats the only one that matters.

Write `feature_importances(tree, input, labels, n_features)`. `tree` is a tree from [`build_tree`](decision-trees-best-split-minimal-tree), grown on `input`, $(N, D)$, and `labels`, $(N,)$. Return the importances, $(D,)$, with $D$ = `n_features`.

```text
{"leaf": True, "prediction": 1}

{"leaf": False, "feature": 0, "threshold": 2.5, "left": ..., "right": ...}
                                                 at most 2.5  above it
```

The starter brings `information_gain(parent, left, right)` along, and `build_tree(input, labels, max_depth)` for your experiments.

### Example

Column 0 is a 0 or a 1, and agrees with the label in 70 % of the rows. Column 1 is pure chance, with 200 different values. Column 2 is a 0 or a 1, also by chance.

```python
rng = np.random.default_rng(0)
useful, noise = rng.integers(0, 2, 200), rng.random(200)
labels = np.where(rng.random(200) < 0.7, useful, 1 - useful)
X = np.column_stack([useful, noise, rng.integers(0, 2, 200)])
for depth in (1, 3, 20):
    tree = build_tree(X, labels, depth)
    print(depth, feature_importances(tree, X, labels, 3).round(2))
```

```text output
1 [1. 0. 0.]
3 [0.66 0.34 0.  ]
20 [0.19 0.78 0.03]
```

### Rules

- A tree that is a single leaf gives zeros, and no `nan`.
- The rows that reach a node are found as in the prediction: at most the threshold goes left.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: take the rows along</summary>

The tree does not say how many rows came by at a node. So walk down with the rows: a function that gets a node and the rows that reach it, adds the part of this node, and calls itself for both sides.

</details>

<details>
<summary>Hint 2: the weight</summary>

The share is taken of *all* $N$ rows, not of the rows of the parent. Divide at the end, or remember $N$ before you start to walk.

</details>

## Theory

### Why the noise wins

Column 0 can be asked once: is it 0 or 1? Then there is nothing left to ask. Column 1 has 200 different values, and between each two of them a threshold. Somewhere among 199 thresholds there is always one at which, by accident, the labels to the left are a little different from those to the right.

A tree that may grow until each leaf is pure needs a question for every accident, and only the noise can supply so many. Each has a small gain, and together they add up to more than the one honest question.

## Explanation

The measure is computed on the rows that the tree has learned from. There, learning by heart is counted as an achievement. That is the root of the trouble, and it is the same in a random forest, whose trees are usually grown deep. The error is smaller if the tree is shallow, as the first two lines of the example show, and if `min_samples_leaf` is large.

The importance says nothing about new rows. To ask that, take rows that the tree has not seen, [shuffle one column](problem-84-feature-importance-from-splits) and see how much worse the predictions get. For the noise column, they do not get worse.

A useful trick in practice: add a column of random numbers yourself. Whatever ranks below it has not shown that it is worth anything.

There is a second trap. If two columns say the same, the tree uses now one, now the other, and each gets half of the importance. Each looks mediocre, though the information is the most important one there is.

## Afterwards

<details>
<summary>What does the importance of a column in a tree add up?</summary>

The gains of all questions about this column, each times the share of the rows that come by there.

</details>

<details>
<summary>Which columns does it favor without reason?</summary>

Those with many different values. They offer many thresholds, and in a deep tree one of them always fits an accident of the training rows.

</details>

<details>
<summary>How do you measure the importance more honestly?</summary>

On rows that the model has not seen: shuffle the column and look how much worse the predictions become.

</details>
