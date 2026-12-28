---
name: problem-87-stacked-predictions
title: Let the models vote on rows that are new to them (stacking)
tags: [ensembles, validation, data-leakage]
difficulty: Intermediate
---

## Statement

You have several models and want to combine them: each gets a weight, and the weights are learned from the data. That is called stacking. The first idea one has fails: if the models predict the same rows that they were trained on, the one that memorized them looks perfect and gets all the weight.

So every prediction has to come from a model that has not seen the row. That is what the parts of a [cross-validation](evaluation-splitting-and-resampling) are for.

- `out_of_fold(X, y, folds, fit)` returns a prediction for each row, `(N,)`. `folds` is a list of pairs `(training rows, test rows)`, and every row is a test row exactly once. `fit(X, y)` trains a model and returns a function that predicts from rows. For each pair, train on the training rows and predict the test rows.
- `stacking_weights(X, y, folds, fits)` returns one weight per model, `(M,)`, for a list `fits` of $M$ such functions. They minimize $\lVert P w - y \rVert^2$, where the columns of $P$, `(N, M)`, are the predictions of the models from `out_of_fold`.

### Example

`memory` returns the value of the closest known row, and `mean` always the mean. The data is noise around 5, so the mean is the best that one can do. When the models predict rows that they know, all the weight goes to the one that memorized them.

```python
def memory(X, y):
    return lambda Q: y[np.abs(Q - X.T).argmin(axis=1)]

def mean(X, y):
    return lambda Q: np.full(len(Q), y.mean())

rng = np.random.default_rng(0)
X, y = rng.uniform(size=(200, 1)), 5 + rng.normal(size=200)
rows = np.arange(200)
known = np.column_stack([fit(X, y)(X) for fit in (memory, mean)])
print(np.linalg.lstsq(known, y, rcond=None)[0].round(2))
folds = [(rows[rows % 5 != i], rows[rows % 5 == i]) for i in range(5)]
print(stacking_weights(X, y, folds, [memory, mean]).round(2))
```

```text output
[1. 0.]
[0.04 0.96]
```

### Rules

- `fit` is called once for each fold, with training rows only.
- The predictions stand in the order of the rows of `X`, whatever the order in the folds is.
- The weights can be negative and need not add up to 1. `np.linalg.lstsq` is allowed.

### Hints

<details>
<summary>Hint 1: an empty array to fill</summary>

Each fold gives you the predictions for its test rows. Where in the result do they belong?

</details>

<details>
<summary>Hint 2: one column per model</summary>

The second function calls the first once for every model. How do you put the results side by side?

</details>

## Explanation

`predictions[test] = ...` writes each result to its own rows. If you join the results of the folds one after the other instead, they stand in the order of the folds. For folds that were not shuffled, that is the same, and so this mistake can go unnoticed for a long time.

After the weights are found, one trains each model once more, on all rows. These final models have seen a little more data than the ones that gave the weights, which is no harm.

The out-of-fold predictions are honest for the models. The *weights* were fitted to all rows, though. The error of the finished combination has to be measured on rows that had no part in any of this.

Models that nearly agree make the least-squares problem shaky: one gets the weight 3, the other -2. A penalty helps, or the condition that all weights are at least 0. [Adding models one at a time](problem-88-blended-prediction) avoids the problem altogether.

The same trick helps whenever a column is made from the labels, such as the mean price for each district. In scikit-learn it is `cross_val_predict`, and `StackingRegressor` does all of this problem.

## Afterwards

<details>
<summary>What are out-of-fold predictions?</summary>

A prediction for every row, each from a model that was trained without this row.

</details>

<details>
<summary>What goes wrong if stacking uses predictions for training rows?</summary>

The model that memorizes best looks perfect and gets the weight. On new rows it is worse than the others.

</details>
