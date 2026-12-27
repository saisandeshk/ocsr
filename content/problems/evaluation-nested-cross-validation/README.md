---
name: evaluation-nested-cross-validation
title: The best of fifty was lucky
tags: [machine-learning, evaluation, cross-validation, hyperparameters]
difficulty: Advanced
---

## Statement

Try fifty settings of a model on data that are pure noise. Each is right in about half of the cases, some a little more often by chance. The best of the fifty comes to 60%, and this is what one would report. The same data have chosen the winner and graded it.

*Nested* cross-validation keeps the two apart, with two loops in each other:

```text
outer loop      [  test  |          training             ]     grades
                           /
inner loop      [ valid | train  | train  | train        ]     chooses
```

For each part of the outer loop: find the best setting with cross-validation *inside of the training rows*. Train once more with it on all of these training rows. Grade this model on the outer test rows, which had no part in anything.

Write `nested_cross_validation(input, labels, param_grid, k_outer, k_inner, train_and_predict_fn, score_fn, seed=None)`. It returns a list with one score for each outer part.

- `train_and_predict_fn(params, train_input, train_labels, test_input)` trains a model and returns its predictions for the last one.
- `score_fn(labels, predictions)` returns a number, higher is better.

The starter brings two functions along: `k_fold_split(n, k, seed)` returns a list of $k$ pairs `(train_rows, test_rows)`, and `grid_search(param_grid, fit_and_score_fn)` returns a dict with `"best_params"`.

### Example

Twenty sets of labels that are pure noise, and forty "models" that say something at random. The naive way finds a good one each time. The nested way says one half, and that is the truth.

```python
def guess(params, X_train, y_train, X_test):
    return np.random.default_rng(params["seed"]).integers(0, 2, size=len(X_test))

def right(labels, predictions):
    return float(np.mean(labels == predictions))

X, grid, naive, nested = np.zeros((60, 1)), {"seed": list(range(40))}, [], []
for i in range(20):
    y = np.random.default_rng(100 + i).integers(0, 2, size=60)
    naive.append(max(right(y, guess({"seed": s}, X, y, X)) for s in grid["seed"]))
    nested += nested_cross_validation(X, y, grid, 5, 3, guess, right, seed=0)
print(np.mean(naive).round(2), np.mean(nested).round(2))
```

```text output
0.63 0.5
```

### Rules

- Use the same `seed` for the outer split and for every inner split.
- The score of a setting in the inner loop is the mean over its `k_inner` parts.
- The outer test rows are given to `train_and_predict_fn` only once, as the last argument, for the final model of this part.

### Hints

<details>
<summary>Hint 1: a function made for each round</summary>

`grid_search` wants a function of the setting alone. Define it inside of the outer loop, so that it knows the training rows of this round.

</details>

<details>
<summary>Hint 2: two kinds of row numbers</summary>

The inner split counts from 0 to the number of *training* rows. Its numbers belong to the smaller table, not to the whole one. Cut out the smaller tables first, and use the inner numbers only on them.

</details>

<details>
<summary>Hint 3: after the choice</summary>

With the best setting, train on *all* training rows of the outer round, not on one of the inner parts.

</details>

## Theory

### Why the best score lies

A measured score is the true quality plus some luck. If one takes the maximum over many, one prefers settings that are good and also those that were lucky. The luck of the winner is, on average, above 0, and it grows with the number of settings and shrinks with the number of test cases. It is not the settings that are wrong. The winner may well be the best choice. Its *score* is wrong.

### What the result is

The list has a score for each outer part, and in each part another setting may have won. So these are not the scores of one model. They grade the *procedure*: "search with this grid on data like these, and you will get about this". The final model comes from running the search once more on all data. Its quality is what the nested loop has estimated.

### What it costs

$k_\text{outer} \cdot (k_\text{inner} \cdot |\text{grid}| + 1)$ trainings. With 5, 3 and 40 settings that is 605. If you have enough data, a test set that nobody touches until the end does the same for the price of one training. The two loops are for small data.

## Explanation

The function `score` is defined anew in each outer round and uses `X` and `y` of that round. This is safe here because it is used before the next round begins. If one collected such functions in a list and called them later, all of them would see the last round: names in a closure are looked up when it runs.

The second hint is the usual mistake. `input[inner_train]` with the numbers of the inner split takes rows of the *whole* table, some of them from the outer test. The program runs, and the result is too good.

In scikit-learn, it takes one line: `cross_val_score(GridSearchCV(model, grid, cv=3), X, y, cv=5)`. The search behaves like a model, and so one can cross-validate it.

## Afterwards

<details>
<summary>What does the inner loop of a nested cross-validation do, and what the outer one?</summary>

The inner one chooses the setting, the outer one grades on rows that had no part in the choice.

</details>

<details>
<summary>Every outer part chose another setting. Is that a problem?</summary>

It shows that the choice is not stable. The scores are still right: they grade the whole procedure, not a single setting.

</details>

<details>
<summary>When do you not need a nested cross-validation?</summary>

When there are enough data for a test set that is used once, at the very end.

</details>
