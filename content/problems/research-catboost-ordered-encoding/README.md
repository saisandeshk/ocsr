---
name: research-catboost-ordered-encoding
title: Leave out your own answer, and it still shines through (CatBoost)
tags: [research, features, leakage]
difficulty: Intermediate
---

## Statement

[Target encoding](data-science-ordinal-target-encoding) replaces a category by the mean of the target over its rows. A row must not see its own answer in this. So one leaves it out, and takes the mean over all *others*. That sounds clean, and it is the worst leak of all. Take a category with 10 rows and 4 ones. A row with the answer 1 gets 3/9, one with the answer 0 gets 4/9. The number says the answer, only the other way round, and a tree needs a single cut to read it.

The authors of *CatBoost* (Prokhorenkova and others, 2018) use the order of the rows. Each row gets a number only from the rows *before* it. With the sum $s$ and the number $n$ of the earlier rows of its category, and a guess $p$ that counts as much as $a$ rows:

$$\frac{s + a\,p}{n + a}$$

Write two functions for the categories `cats`, a list, and the targets `y`, an array of shape $(N,)$. Both return an array of shape $(N,)$.

- `leave_one_out(cats, y)`: for each row the mean of `y` over all other rows of its category. If there are none, the mean of all `y`.
- `ordered(cats, y, prior, a)`: for each row the number from the rows before it, in the order in which they are given.

### Example

2,000 rows in 40 categories, and targets that are pure chance. There is nothing to learn, so no feature should be better than random numbers.

```python
rng = np.random.default_rng(0)
cats = rng.integers(0, 40, 2000).tolist()
y = rng.integers(0, 2, 2000).astype(float)

def seen_by_a_tree(feature):
    """How often a single cut within each category gets the answer right."""
    right = 0
    for c in set(cats):
        f, t = feature[np.array(cats) == c], y[np.array(cats) == c]
        right += max(max(np.sum((f > v) == t), np.sum((f <= v) == t)) for v in f)
    return right / len(y)

print("others:", round(seen_by_a_tree(leave_one_out(cats, y)), 3))
print("before:", round(seen_by_a_tree(ordered(cats, y, 0.5, 1.0)), 3))
print("dice:  ", round(seen_by_a_tree(rng.random(2000)), 3))
print(ordered(["a", "b", "a", "a"], np.array([1.0, 0.0, 0.0, 1.0]), 0.5, 1.0))
```

```text output
others: 1.0
before: 0.654
dice:   0.642
[0.5  0.5  0.75 0.5 ]
```

### Rules

- The targets are any numbers, not only 0 and 1. `a` is above 0.
- The categories can be texts or numbers. 200,000 rows should take less than a second.

### Hints

<details>
<summary>Hint 1: sums and counts</summary>

For each category, keep a sum and a count in a dictionary. For the others, first go through all rows, and then subtract each row from its own category.

</details>

<details>
<summary>Hint 2: first read, then write</summary>

In `ordered`, a row first gets its number, and only after that its target is added to the sum.

</details>

## Theory

### Why leaving out gives it away

Within a category, $s$ and $n$ are the same for all rows. The mean of the others is $(s - y_i) / (n - 1)$, and the only thing in it that differs from row to row is $y_i$. So within a category this feature *is* the answer, turned around and shrunk. For new data the turned around part is missing, since there is no answer to leave out, and the model fails.

With the order, the number of row $i$ is calculated from rows that say nothing about $y_i$. No matter what the model does with it, it cannot find the answer in there. In the example, a cut still seems to get two of three right. That is chance: the best of fifty cuts in fifty rows looks better than a coin, and it does so with random numbers as well.

### The price

The first rows of a category have a number that comes from few rows, or from the guess alone. So the feature is noisy for them. CatBoost draws several random orders and uses another one for each tree. Then no row is always first.

## Explanation

For new data there is no order. All training rows are "before", and the same formula is used with all sums.

If the rows have a time, the time is the order. It is also the more honest test, since in use the model will know only the past.

The paper calls the general problem *prediction shift*. Boosting has it in a second place, too: the residuals of each tree are calculated with a model that has seen the same rows. CatBoost uses the order there as well, and that is what it is known for.

The folds on the other page solve the same problem in another way. There, all rows of a fold get the same number for a category, so nothing about the single row is in it.

## Afterwards

<details>
<summary>A category is encoded by the mean target of all other rows of the category. Why does this leak?</summary>

Within a category, only the row's own answer changes the number: a high answer makes the mean of the others lower. One cut reads it back.

</details>

<details>
<summary>How does CatBoost encode categories without a leak?</summary>

It puts the rows into a random order, and each one gets a number only from the rows before it, with a prior guess for the first ones.

</details>
