---
name: problem-84-feature-importance-from-splits
title: Shuffle a column and see what breaks (permutation importance)
tags: [interpretability, evaluation]
difficulty: Beginner
---

## Statement

Which columns does a model use? For a tree one can look at the splits, for a line at the weights. There is also a question that works for every model, even for one whose inside you cannot see: how much worse does it get if a column holds nonsense?

Nonsense that looks real is made by shuffling. The column keeps all of its values, so it stays believable, but each value now stands in a random row.

Write `importance(predict, X, y, repeats, seed=None)`. `predict` takes rows `(N, d)` and returns `(N,)`. The result is `(d,)`: for each column, the mean squared error with this column shuffled, minus the error with the true `X`. Shuffle each column `repeats` times and take the mean.

### Example

The model uses column 0 a lot, column 1 a little, and column 2 not at all.

```python
def predict(X):
    return 3 * X[:, 0] + X[:, 1]

rng = np.random.default_rng(0)
X = rng.normal(size=(1000, 3))
y = predict(X) + rng.normal(size=1000)
print(importance(predict, X, y, repeats=10, seed=0).round(1))
```

```text output
[17.5  1.9  0. ]
```

### Rules

- Only one column is shuffled at a time. All others stay in their places.
- The `X` of the caller keeps its numbers.
- Take the shuffles from one `np.random.default_rng(seed)`.

### Hints

<details>
<summary>Hint 1: put it back</summary>

After column 0 was shuffled, it has to be in order again before column 1 is. What is the safest way to make sure of that?

</details>

<details>
<summary>Hint 2: the column and not the table</summary>

What does `rng.shuffle` do with a table: does it mix the values of each column, or does it move whole rows? What do you have to hand it, so that only one column is mixed?

</details>

## Theory

### What the number means

Take a model that is right except for noise, $y = f(x) + \varepsilon$ with $f(x) = w_1 x_1 + \dots + w_d x_d$. If column $j$ is shuffled, the prediction in a row changes by $w_j (x_j' - x_j)$, where $x_j'$ is a value from a random row. The mean square of the difference of two random values is twice the variance. So the error rises by

$$2\, w_j^2\, \text{Var}(x_j)$$

In the example this is about 18 and 2. The importance grows with the square of the weight, and it takes into account how much the column varies. A large weight on a column that hardly moves is not important.

## Explanation

Each shuffle works on a fresh copy. Shuffling in place and forgetting to put the column back destroys one column after the other, and the last one looks as important as all of them together.

Why not fill the column with zeros? A model may have never seen a zero there, for example for a person's height, and then it does something wild. You would measure how it handles impossible rows, and not how much it needs the column.

Three things to know before you trust the numbers. They describe this model, and not the world: a poor model can ignore a column that matters. They need rows that the model was not trained on, because a model that memorized its rows seems to need every column. And if two columns say the same, the model can take from one what it loses in the other, so both look unimportant. Then shuffle them together.

Trees offer another number for free, the sum of the improvements over all splits on a column. It comes from the training rows and favors columns with many different values, even random ones. scikit-learn has both, `feature_importances_` and `permutation_importance`.

## Afterwards

<details>
<summary>How do you find out which columns any model uses, without looking inside?</summary>

Shuffle one column at a time and measure how much the error on unseen rows rises.

</details>

<details>
<summary>When does an important column look unimportant if it is shuffled?</summary>

If another column says nearly the same. The model takes from one what it loses in the other.

</details>

<details>
<summary>Why shuffle a column and not fill it with zeros?</summary>

Shuffled values are all possible ones. A zero may never occur in this column, and the model then does something wild.

</details>
