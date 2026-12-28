---
name: ensembles-random-forest-regression-oob
title: A test set for free
tags: [machine-learning, ensembles, evaluation]
difficulty: Intermediate
---

## Statement

How good is a forest on rows that it has not seen? Usually you set some rows aside to find out, and lose them for training. With [bagging](ensembles-bagging) you need not. Each tree has drawn its rows at random, and about 37% of them it never drew. They are *out of its bag*, and for this one tree they are new.

So every row can be predicted by the trees that do not know it, and only by them. The mean squared error of these predictions is the *out-of-bag error*.

Write two functions.

`bootstrap_sample_with_oob(input, targets, seed=None)` returns three things: the drawn rows, their targets, and `oob_indices`, the numbers of the rows that were never drawn, from small to large.

`oob_error(forest, input, targets)` returns the out-of-bag error as a `float`. `forest` is a list of pairs `(tree, oob_indices)`.

```text
          row 0  row 1  row 2
tree A     new           new        predicts 2 for everything
tree B            new    new        predicts 4 for everything
          -----  -----  -----
mean        2      4      3
target      3      5     10
error       1      1     49         the mean is 17
```

The starter brings the other parts, ready to use: `predict_regression_tree(tree, input)`, `train_random_forest_regressor` and `predict_random_forest_regressor`, which returns the mean of what all trees say.

### Example

The table above.

```python
two, four = {"leaf": True, "prediction": 2.0}, {"leaf": True, "prediction": 4.0}
forest = [(two, np.array([0, 2])), (four, np.array([1, 2]))]
print(oob_error(forest, np.zeros((3, 1)), np.array([3.0, 5.0, 10.0])))

_, drawn, new = bootstrap_sample_with_oob(np.zeros((8, 1)), np.arange(8.0), seed=0)
print(drawn, new)
```

```text output
17.0
[6. 5. 4. 2. 2. 0. 0. 0.] [1 3 7]
```

### Rules

- As before: `np.random.default_rng(seed)`, and one call `integers(0, N, size=N)` for the row numbers.
- A row that every tree has drawn has no prediction. It is left out of the mean. With no such prediction at all, return `nan`.
- A tree may have drawn all rows. Its `oob_indices` are empty then.

### Hints

<details>
<summary>Hint 1: who was never drawn</summary>

Start with an array of $N$ times `True`, and set all drawn places to `False`. That a place is drawn twice does no harm. Which NumPy function returns the places that are still `True`?

</details>

<details>
<summary>Hint 2: two running tables</summary>

For each row, keep the sum of the predictions that it got, and how many there were. Go through the trees, and let each add to its own `oob_indices`.

</details>

<details>
<summary>Hint 3: the rows without a prediction</summary>

After the last tree, a mask `count > 0` says which rows can be judged. Use it for the sums, the counts and the targets.

</details>

## Theory

### Why it is an honest test

For row 5, the trees that never drew it form a small forest of about 37% of all trees. This forest was trained without row 5, so its error there is an error on new data. Each row has another such forest, and over all rows, the mean says how well a forest of this kind does on rows it does not know.

It is a little too strict. The forest that is used in the end has all trees, and with more trees the error is smaller. With a few hundred trees, there is hardly a difference.

### Why the error on the training rows says nothing

A deep tree predicts the rows it has drawn almost perfectly, noise included. For each row, about 63% of the trees have seen it, and they pull the mean towards its target. The error looks small, and says more about the memory of the trees than about their use.

## Explanation

`sums[oob] += ...` adds to the right rows because `oob_indices` holds each row only once. With numbers that come up twice, NumPy would add only once for them, and `np.add.at` would be needed.

Dividing first and looking for rows without a prediction afterwards gives `0 / 0`. The mask before the division keeps those rows out. Counted as an error of 0, they would make the forest look better than it is.

In scikit-learn, `RandomForestRegressor(oob_score=True)` computes it while it trains, and returns $R^2$ in place of the error. The out-of-bag rows are no help with data in which rows belong together, such as several measurements of the same patient. A tree then knows the patient from another row, and the row is not new.

## Afterwards

<details>
<summary>How can a random forest test itself without rows that were set aside?</summary>

Each row is predicted only by the trees that did not draw it for their training. For them it is new.

</details>

<details>
<summary>How large a share of the trees has not seen a given row?</summary>

About 37%, since the probability to be missed by $N$ draws comes near $1/e$.

</details>

<details>
<summary>When does the out-of-bag error look better than it should?</summary>

When rows belong together, such as several of the same person. A tree can know the person from other rows, so the row is not really new to it.

</details>
