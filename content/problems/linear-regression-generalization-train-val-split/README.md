---
name: linear-regression-generalization-train-val-split
title: Ask about rows it has never seen (training and validation)
tags: [machine-learning, evaluation, overfitting]
difficulty: Beginner
---

## Statement

A model that is right on all rows that it has learned from may have understood them, or learned them by heart. From these rows alone nobody can tell. So one puts some rows away *before* the training, and asks about them afterwards. How much worse the model is there is called the *generalization gap*.

Write two functions. `input` is $(N, D)$, and `target` is $(N,)$ and holds the label of each row.

- `train_val_split(input, target, val_fraction=0.2, seed=None)` shuffles the rows and puts a part of them away. It returns four arrays: `input_train, target_train, input_val, target_val`.
- `errors(fit, input, target, val_fraction=0.2, seed=None)` splits the rows, trains on the first part only, and returns the pair `(train_error, val_error)`: the share of wrong labels on the rows that the model has seen, and on those that it has not, as floats. `fit(X, y)` trains a new model and returns it as a function `predict(X)`, which gives a label for each row.

`by_heart` in the starter is such a `fit`. Its model keeps all rows, and for a new one it repeats the label of the closest.

### Example

First, labels with a rule in them. Then labels that were thrown with a coin, in which there is nothing to learn. On its own rows, the model makes no mistake in either case.

```python
rng = np.random.default_rng(0)
X = rng.random((500, 2))
rule = (X[:, 0] > X[:, 1]).astype(int)
coin = rng.integers(0, 2, size=500)
print(errors(by_heart, X, rule, seed=0))
print(errors(by_heart, X, coin, seed=0))
```

```text output
(0.0, 0.04)
(0.0, 0.43)
```

### Rules

- Take `order = np.random.default_rng(seed).permutation(N)`, once. Its first `round(N * val_fraction)` row numbers are the validation rows. The others, in the order in which they stand there, are the training rows.
- A row and its label stay together.
- There is at least one row on each side. The arrays that are passed in stay as they are.

### Hints

<details>
<summary>Hint 1: one order for two arrays</summary>

If you shuffle `input` and then shuffle `target`, they get two different orders. What can be used as an index for both?

</details>

<details>
<summary>Hint 2: who may see what</summary>

`fit` is called once, and gets two of the four arrays. The model that it returns is asked twice.

</details>

## Explanation

The error on the training rows is 0 for the rule and 0 for the coin. It says nothing about which of the two is in the data. The validation error does: with the coin it is about one half, which is what guessing gives.

Why shuffle at all? Files are often sorted, by date, by city or by the label. If the last fifth is put away unshuffled, the model may be tested on a city that it has never seen, or on a single label. For data that will be used to look into the future, the last part is the right choice, though: there, shuffling would let the model [learn from tomorrow](problem-42-time-series-lag-feature).

If `input` and `target` are shuffled separately, there is no error message. Every row gets the label of another one, and the model learns coins. Its training error is still 0 if it learns by heart, and only the validation error shows that something is wrong.

A validation set wears out. If you try a hundred models and take the one with the smallest validation error, this error is [too good](evaluation-nested-cross-validation), since luck was among the reasons for the choice. So one keeps a third part, the test rows, and looks at it once, at the end.

## Afterwards

<details>
<summary>A model makes no mistakes on its training rows. What does that say about new rows?</summary>

Nothing. A model that repeats the closest row is right there even if the labels were thrown with a coin.

</details>

<details>
<summary>What happens if you shuffle the rows and the labels each for themselves?</summary>

Every row gets the label of another one. There is no error message, and there is nothing left to learn.

</details>

<details>
<summary>When must you not shuffle before you split?</summary>

If the model shall look into the future. Then the last part in time is put away.

</details>
