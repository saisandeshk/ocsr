---
name: semi-supervised-co-training-selection
title: Two teachers who have read different books (co-training)
tags: [semi-supervised, pseudo-labels]
difficulty: Intermediate
---

## Statement

A web page can be judged by the words on it, or by the words of the links that lead to it. Each view alone would be enough. Train a model on each of the two, with the few labels that there are. Now let each of them label the rows of which it is most sure, and give these labels to *both*. What is a clear case in one view is often a difficult one in the other, so each learns from the other something that it could not have found out alone.

This is *co-training*. If a model teaches only itself, it is called *self-training*, and it can go badly wrong.

`A` and `B` are the two views of the same rows, $(N, D_A)$ and $(N, D_B)$. `y` is $(N,)$ with 0, 1, or $-1$ for "no label". `sure(X, y, X_new)` in the starter trains a small model on the labeled rows of one view and returns the probabilities of both classes for new rows, $(M, 2)$.

- `most_sure(P, n)` returns the row numbers of `P`, $(M, 2)$, that get a label, as a pair of arrays: the `n` rows with the largest probability of class 0, and the `n` rows with the largest one of class 1. The largest comes first in each.
- `co_train(A, B, y, rounds, n)` returns the labels after so many rounds, $(N,)$. A round does this for view `A` and then for view `B`: train on all rows that have a label by now, look at all rows without one, and let `most_sure` pick `n` for each class. These get their labels at once, so view `B` already learns from what `A` has said.

### Example

Each view has three columns. The first one says something about the class. The second one is even more striking, and has nothing to do with it: day or night, for example, in photographs of cats and dogs. There are 8 labels for 400 rows. How often is a model for view `A` right, at the start, after teaching itself, after learning from `B`, and with all 400 labels? The mean of 20 tries.

```python
def view(rng, truth):
    night = rng.integers(0, 2, len(truth))
    columns = [3 * truth - 1.5, 4 * night - 2, 0 * truth]
    return np.column_stack(columns) + rng.normal(size=(len(truth), 3))

def right(V, y, truth):
    return (sure(V[y >= 0], y[y >= 0], V).argmax(axis=1) == truth).mean()

results = []
for seed in range(20):
    rng, truth = np.random.default_rng(seed), np.arange(400) % 2
    A, B = view(rng, truth), view(rng, truth)
    y = np.where(np.arange(400) < 8, truth, -1)
    ways = y, co_train(A, A, y, 40, 2), co_train(A, B, y, 40, 2), truth
    results.append([right(A, labels, truth) for labels in ways])
print(np.mean(results, axis=0).round(2))
```

```text output
[0.85 0.5  0.92 0.93]
```

### Rules

- Of rows with equal probabilities, those with the smaller number come first.
- If a row is among the picks for both classes, it gets the class that is more likely for it, and 0 if both are equal. It appears in only one of the two arrays then, and nobody takes its place in the other one.
- If there are fewer than `n` rows, take all that there are. When every row has a label, stop.
- Labels that were given stay. `y` is not changed.

### Hints

<details>
<summary>Hint 1: from places to row numbers</summary>

`most_sure` sees only the rows without a label. `free = np.flatnonzero(y < 0)` remembers their numbers in the whole table, so `free[picks]` leads back.

</details>

<details>
<summary>Hint 2: the largest first, and ties in order</summary>

`np.argsort(-p, kind="stable")` sorts from the largest down and keeps the order of equal ones.

</details>

## Theory

### Why two views are worth more than one

With 8 labels, there are by accident a few more nights among the dogs. So the model believes a little that night means dog. The rows of which it is most sure are those in which *everything* speaks for a dog, the night included. They get the label dog, and now the model has seen many dogs at night and none by day. It believes this more firmly, and picks accordingly. After some rounds it tells day from night, and is right about dogs as often as a coin.

The second view breaks this circle. Suppose that within each class, the two views are independent. Then the rows of which $A$ is sure are, seen from view $B$, a *random* sample of their class: whether it is night in $B$ does not depend on what made $A$ sure. They are ordinary labeled rows for $B$, with a few wrong ones among them. That is what $B$ needs.

### Why the same number for each class

If one took the surest rows of any class, a small preference for one class would grow: more rows of it get a label, the model learns that it is frequent, and prefers it even more. With `n` for each class, the shares stay in balance.

## Explanation

Eight labels and a second view are nearly as good here as 400 labels. That is the good case: the views are independent, and the classes equally frequent. If it is night in both views at the same time, the advantage is gone. Try it.

Self-training is not always this bad. If the class is the most striking difference in the data, a model that teaches itself finds it as well. The trouble is that nobody tells you whether it is.

A label once given is never taken back. In the beginning, when the models are weak, wrong ones slip in and are passed on. So one takes few rows in each round, and stops before the doubtful ones at the end get their turn. There are variants with a threshold: only rows with a probability above 0.95 get a label. For that, the [probabilities](evaluation-calibration) must mean something.

The idea lives on in many forms. In *tri-training*, two models outvote the third one. In methods such as FixMatch, the two views are two disturbed versions of the same picture, and a network has to give both the same label.

## Afterwards

<details>
<summary>What must be true of the two views for co-training to work?</summary>

Each has to be enough by itself, and within a class they should be independent of each other.

</details>

<details>
<summary>How can a model that teaches itself get worse than it was at the start?</summary>

It gives labels to the rows that agree with an accident in its first labels. That strengthens the accident, until the model follows the most striking difference in the data and not the class.

</details>

<details>
<summary>Why does one take the same number of rows for each class?</summary>

Otherwise a small preference for one class grows from round to round.

</details>
