---
name: decision-trees-pruning
title: Cut the tree back
tags: [machine-learning, decision-trees, overfitting]
difficulty: Intermediate
---

## Statement

A tree that may grow as deep as it likes ends when every leaf is pure. By then it has learned its training rows by heart, together with every label that was wrong in them. On new rows, those branches make mistakes. There are two ways to prevent it: to stop earlier, or to cut back afterwards.

Write two functions.

`build_tree_pre_pruned(input, labels, max_depth, min_samples_leaf=1)` grows a [tree](decision-trees-best-split-minimal-tree) and stops earlier. If one side of the best question has fewer than `min_samples_leaf` rows, the node becomes a leaf. Every node, leaf or not, also remembers `default`, the most frequent label of the training rows that came by. So a node is one of these two:

```text
{"leaf": True, "prediction": 1, "default": 1}

{"leaf": False, "feature": 0, "threshold": 2.5, "default": 1,
 "left": ..., "right": ...}
```

`prune_tree(tree, input_val, labels_val)` cuts back. It gets rows that the tree has not seen and goes through the nodes from the bottom to the top. At each node that asks a question, it compares two numbers of mistakes on the new rows that come by there: that of the branch as it is now, and that of a single leaf that says `default`. If the leaf makes no more mistakes than the branch, it takes its place. It returns the new tree.

The starter brings `find_best_split(input, labels)` along, which returns `(feature, threshold, gain)` or `None`, and `gini_impurity(labels)` and `predict_tree(tree, input)`.

### Example

The label at 2 is a mistake in the data. The tree has built a small room for it, and four new rows show that nobody lives there.

```python
X = np.arange(1.0, 9.0)[:, None]
y = np.array([0, 1, 0, 0, 1, 1, 1, 1])
tree = build_tree_pre_pruned(X, y, max_depth=9)

X_val, y_val = np.array([[1.9], [2.2], [3.0], [6.0]]), np.array([0, 0, 0, 1])
print(predict_tree(tree, X_val))
small = prune_tree(tree, X_val, y_val)
print(predict_tree(small, X_val))
print(small["threshold"], small["left"], small["right"], sep="\n")
```

```text output
[1 1 0 1]
[0 0 0 1]
4.5
{'leaf': True, 'prediction': 0, 'default': 0}
{'leaf': True, 'prediction': 1, 'default': 1}
```

### Rules

- With `max_depth` 0 the tree is a single leaf. Each question below the top uses up one level of depth.
- Among equally frequent labels, `default` is the smallest. A leaf predicts its `default`.
- `prune_tree` does not change the tree that it gets. The new one has the same form, with `default` in every node.
- If no new row comes by at a node, both numbers are 0, and the leaf takes the place of the branch.

### Hints

<details>
<summary>Hint 1: from the bottom to the top</summary>

A node can only be judged once its two branches are as they will be. So the function first calls itself for `left` and `right`, and looks at the node afterwards.

</details>

<details>
<summary>Hint 2: who comes by</summary>

The question of the node divides the new rows as it divided the old ones. The left branch only gets the rows that go left.

</details>

<details>
<summary>Hint 3: a new node from an old one</summary>

`{**node, "left": a, "right": b}` is a copy with two entries replaced. `predict_tree` works for any branch, not only for a whole tree.

</details>

## Theory

### Why the training rows cannot judge

On the training rows, a deeper tree is never worse than a smaller one: each question was chosen because it made the groups purer there. Counted on those rows, no branch would ever fall. Only rows that had no say in the building can tell a rule from an accident.

### Why the bottom comes first

A branch may hold one good question and, below it, two that are accidents. Judged from the top, the whole branch would be compared with a leaf at once, with all its mistakes, and might fall. From the bottom, the two accidents go first. Then the good question stands alone, and it stays.

## Explanation

The leaf wins a draw. Of two trees that do equally well on new rows, the smaller one is kept, since it has less that could be an accident.

What a new leaf says comes from the training rows, by way of `default`. There are more of them, and the new rows are there to judge. A leaf that took its label from the same rows by which it is judged would look better than it is.

These new rows are used up afterwards. The tree was shaped by them, so the number of its mistakes on them is too good, and an honest test needs a third set.

Scikit-learn stops early with `max_depth` and `min_samples_leaf`, where it goes on to the next best question that leaves enough rows on both sides. For cutting back it has `ccp_alpha`: each leaf has a price, and a branch has to lower the training error by more than the price of its leaves. The right price is found with cross-validation, so that no rows have to be set aside.

## Afterwards

<details>
<summary>Why can the training rows not tell which branches of a tree are superfluous?</summary>

Every branch was built because it lowers the errors on them. An accident in the data looks exactly like a rule there.

</details>

<details>
<summary>In which order are the nodes of a tree judged when it is cut back, and why?</summary>

From the bottom to the top. A good question is then judged without the bad ones below it, which are gone already.

</details>

<details>
<summary>What is the difference between stopping early and cutting back?</summary>

Stopping early decides before anything below the node is known, and can miss a good question behind a poor one. Cutting back sees the whole branch, but it costs building it, and rows to judge it by.

</details>
