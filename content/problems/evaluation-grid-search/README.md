---
name: evaluation-grid-search
title: Try every combination
tags: [machine-learning, hyperparameters]
difficulty: Beginner
---

## Statement

How deep should the trees be, how large the learning rate, how many trees? A model cannot learn these numbers itself, somebody has to choose them before the training. The plainest way is to write down a few values for each and to try all combinations.

Write two functions.

`generate_param_combinations(param_grid)` takes a dict that has a list of values for each name, and returns a list of dicts, one for each combination. The last name runs fastest, as in nested loops.

`grid_search(param_grid, fit_and_score_fn)` calls `fit_and_score_fn(params)` once for each combination. It trains a model with these numbers and returns a score, where higher is better. Return a dict with

- `"best_params"`: the combination with the highest score, the first of equally good ones,
- `"best_score"`: its score,
- `"all_scores"`: a list of all pairs `(params, score)`, in the order in which they were tried.

### Example

```python
grid = {"rate": [0.1, 0.01], "depth": [2, 3, 4]}
for params in generate_param_combinations(grid)[:4]:
    print(params)

def score(params):
    return -abs(params["depth"] - 3) - params["rate"]

found = grid_search(grid, score)
print(found["best_params"], found["best_score"], len(found["all_scores"]))
```

```text output
{'rate': 0.1, 'depth': 2}
{'rate': 0.1, 'depth': 3}
{'rate': 0.1, 'depth': 4}
{'rate': 0.01, 'depth': 2}
{'rate': 0.01, 'depth': 3} -0.01 6
```

### Rules

- It works for any number of names. An empty grid has one combination, the empty dict.
- Scores can be negative. A score of `nan`, from a training that has failed, never wins, and it stays in the list.
- If `fit_and_score_fn` changes the dict that it gets, the results must not suffer.

### Hints

<details>
<summary>Hint 1: loops for any number of names</summary>

`itertools.product(a, b, c)` gives all combinations, with the last one running fastest. How do you hand it the lists of a dict, however many there are?

</details>

<details>
<summary>Hint 2: names and values together again</summary>

`dict(zip(names, values))` makes a dict out of the names and one tuple.

</details>

<details>
<summary>Hint 3: nan</summary>

Every comparison with `nan` is false. If your first best value is $-\infty$ and you ask `score > best`, what happens when a `nan` comes, and what if you asked the other way round?

</details>

## Theory

### How the number grows

Three names with five values each are 125 trainings, five names 3,125. If one takes ten minutes, the second is three weeks. A grid is fine for two or three numbers. For more, [drawing at random](evaluation-random-search) does better with the same effort.

### The grid should not be even

Learning rates of 0.1, 0.2 and 0.3 are nearly the same. 0.1, 0.01 and 0.001 are different worlds. For everything that acts as a factor, take steps by a factor: learning rates, prices on weights, numbers of units.

If the best value lies at the edge of the grid, the grid was in the wrong place. Move it and search again.

### The best score is too good

The winner of 125 has won partly by luck, and its score contains this luck. With many combinations and little data, this can be several points. Report the score on data that had no part in the choice, or use a [second loop](evaluation-nested-cross-validation) around the search.

## Explanation

The strict comparison `score > best` keeps the first of equal ones and lets `nan` never win.

`fit_and_score_fn(dict(params))` hands over a copy. A function that takes something out of the dict with `pop`, which many do, would otherwise damage the list of results and the best combination.

If all scores are `nan`, `best_params` is `None` here. A caller sees at once that something is wrong, which is better than a random winner.

In scikit-learn: `GridSearchCV(model, grid, cv=5, n_jobs=-1)`. The combinations know nothing of each other, so they can run on all cores at once.

## Afterwards

<details>
<summary>How many trainings does a grid with 4 names and 5 values each need?</summary>

$5^4 = 625$, and with 5-fold cross-validation 3,125.

</details>

<details>
<summary>The best learning rate of your search is the smallest one in the grid. What do you do?</summary>

Extend the grid to smaller values. At the edge, you do not know whether it gets better beyond it.

</details>

<details>
<summary>Why is the best score of a search too optimistic?</summary>

The winner was also lucky. The luck is part of its score, and it will not come again on new data.

</details>
