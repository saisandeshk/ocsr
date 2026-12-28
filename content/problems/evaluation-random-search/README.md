---
name: evaluation-random-search
title: Why chance beats a grid
tags: [machine-learning, hyperparameters, sampling]
difficulty: Intermediate
---

## Statement

You can afford nine trainings and have two numbers to choose, the learning rate and the dropout. A grid tries three values of each. Usually one of the two hardly matters, and nobody knows beforehand which. Then nine trainings have tried only three values of the one that does. Nine *random* points try nine.

```text
grid                       at random
 x     x     x              x   x
                                    x   x
 x     x     x                x
                             x       x
 x     x     x                   x      x
 |     |     |              |||||| | |  |
 3 different learning rates     9 different ones
```

Write two functions.

`sample_params(space, rng)` draws one combination. `space` is a dict that says for each name where to draw from:

| | drawn |
| --- | --- |
| a list | one of its items, each equally likely |
| `("uniform", low, high)` | a number between the two |
| `("log", low, high)` | a number between the two, evenly on a *logarithmic* scale: from 0.0001 to 0.1, each power of ten gets a third of the draws |

`random_search(space, n_iter, fit_and_score_fn, seed=None)` draws `n_iter` combinations, calls `fit_and_score_fn(params)` for each, and returns the same dict as the [grid search](evaluation-grid-search): `"best_params"` and `"best_score"` of the highest score, the first of equal ones, and `"all_scores"`, a list of all pairs `(params, score)` in the order of the draws.

### Example

Learning rates between 0.0001 and 0.1. With a uniform draw, nine in ten would lie above 0.01.

```python
rng = np.random.default_rng(0)
space = {"rate": ("log", 1e-4, 1e-1), "depth": [2, 3, 4]}
rates = np.array([sample_params(space, rng)["rate"] for _ in range(3000)])
for low in (1e-4, 1e-3, 1e-2):
    print(low, np.mean((rates >= low) & (rates < 10 * low)).round(2))

def score(params):
    return -abs(np.log10(params["rate"]) + 2) - params["depth"]

best = random_search(space, 200, score, seed=0)["best_params"]
print(best["depth"], round(best["rate"], 4))
```

```text output
0.0001 0.33
0.001 0.34
0.01 0.33
2 0.0102
```

### Rules

- One generator for the whole search, `np.random.default_rng(seed)`. The names are drawn in the order of the dict, with one call each: `rng.integers(len(items))` for a list, `rng.uniform(…)` for the other two.
- Items of a list come out as they are, not turned into NumPy types.
- A score of `nan`, from a training that has failed, never wins. If `fit_and_score_fn` changes the dict that it gets, the results must not suffer.
- A kind that is neither `"uniform"` nor `"log"` raises a `ValueError`.

### Hints

<details>
<summary>Hint 1: evenly on a logarithmic scale</summary>

Draw evenly between the logarithms of the two limits. What do you have to do with the number that comes out?

</details>

<details>
<summary>Hint 2: the seed</summary>

If the generator is made anew from the seed in each round, all combinations are the same one.

</details>

## Theory

### How many draws are enough?

Say 5% of all combinations are so good that you would be content. A single draw misses them with a probability of 0.95, and $n$ draws with $0.95^n$. After 59 draws, the probability that at least one of them was among the best 5% is more than 95%. This number does not depend on how many names there are. A grid with five values for five names needs 3,125 trainings.

### Why a logarithmic scale

Doubling a learning rate from 0.001 to 0.002 matters about as much as doubling it from 0.01 to 0.02. A uniform draw from 0.0001 to 0.1 lands below 0.001 in one of a hundred cases, although this is where the answer may be. Everything that works as a factor belongs on a logarithmic scale.

## Explanation

`math.exp(rng.uniform(math.log(low), math.log(high)))` is the whole draw. Any base works, as long as it is the same both times.

`items[rng.integers(len(items))]` returns the item itself. `rng.choice(items)` turns the list into an array first: a list with numbers and texts becomes all texts, and `None` or a tuple as an item causes trouble.

A random search can be stopped at any time and continued later, and its trainings can run side by side. Methods such as Bayesian optimization learn from the earlier results where to look next. They need fewer trainings and are worth it when each takes hours.

In scikit-learn: `RandomizedSearchCV`, with `scipy.stats.loguniform(1e-4, 1e-1)` for the logarithmic scale.

## Afterwards

<details>
<summary>Why does a random search with nine trainings see more than a grid of three by three?</summary>

It tries nine different values of each number, the grid only three. If only one of the two matters, six trainings of the grid are wasted.

</details>

<details>
<summary>How many random draws do you need to hit the best 5% with a probability of 95%?</summary>

About 60, since $0.95^{59} < 0.05$, however many numbers there are to choose.

</details>

<details>
<summary>How do you draw a learning rate between 0.0001 and 0.1?</summary>

Evenly between the logarithms of the limits, and then take the exponential.

</details>
