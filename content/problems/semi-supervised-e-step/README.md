---
name: semi-supervised-e-step
title: Four labels and four hundred rows without one (EM with labels)
tags: [semi-supervised, expectation-maximization, probability]
difficulty: Advanced
---

## Statement

Pictures cost nothing, and a doctor who labels them costs a lot. So there are four rows with a label and four hundred without. The rows without labels still say something: where the heaps are. If each class is one heap, two or three labels are enough to give the heaps their names.

A [mixture of normal distributions](problem-98-gmm-responsibility) can use both kinds of rows. It goes around the same circle as always, with one change. A row with a label is not asked where it belongs. It belongs to its class, with certainty.

How much should a row without a label count, compared with one that has one? That is a number, the *weight*. With 1, both count the same. With 0, only the labels count.

A model is a tuple `(shares, means, covs)` with the shapes $(K,)$, $(K, d)$ and $(K, d, d)$. `X` is $(N, d)$, and `y` is $(N,)$ with the class $0$ to $K - 1$, or $-1$ if it is unknown.

- `known_responsibilities(X, y, model, weight=1.0)` returns how much each row counts for each group, $(N, K)$. A row with a label has 1 for its class and 0 elsewhere. A row without one has the responsibilities of the mixture, times `weight`.
- `semi_em(X, y, model, rounds, weight=1.0)` does this step and then computes the groups anew, `rounds` times, and returns the model. The shares have to add up to 1, for each weight.

The starter brings `responsibilities(X, shares, means, covs)` along, which returns the pair of $r$, $(N, K)$, and the log-likelihood, and `groups_from(X, r)`, which returns new shares, means and covariances from weights $(N, K)$. `start(X, y)` makes a first model out of the labeled rows alone.

### Example

Two heaps, two labels in each, and 0, 5 or 30 rounds. Then 20 labels, and among the rows without one are 300 strangers that belong to neither class, such as pictures of something else. How often is the model right on the rows of the two classes, if rows without labels count 0, 0.01 or 1?

```python
def right(X, y, truth, weight, rounds):
    model = semi_em(X, y, start(X, y), rounds, weight)
    answers = responsibilities(X[: len(truth)], *model)[0].argmax(axis=1)
    return float((answers == truth).mean().round(2))

rng = np.random.default_rng(0)
number, truth = np.arange(400), np.arange(400) % 2
X = rng.normal(size=(400, 2)) + 3 * truth[:, None] * [1, 0.5]
y = np.where(number < 4, truth, -1)
print([right(X, y, truth, 1.0, rounds) for rounds in (0, 5, 30)])

strangers = rng.normal(size=(300, 2)) + [0, 8]
X = np.vstack([X, strangers])
y = np.append(np.where(number < 20, truth, -1), np.full(300, -1))
print([right(X, y, truth, weight, 50) for weight in (0.0, 0.01, 1.0)])
```

```text output
[0.93, 0.95, 0.95]
[0.9, 0.94, 0.51]
```

### Rules

- `groups_from` divides the sums of the columns by the number of rows. If some rows count less than 1, the shares no longer add up to 1. Put that right.
- Every class has at least one labeled row.
- With 0 rounds, the model comes back as it was. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: overwrite some rows</summary>

Compute the responsibilities for all rows first. `np.eye(K)[y[known]]` gives the rows with a single 1 for those that have a label.

</details>

<details>
<summary>Hint 2: all six numbers of a model</summary>

`responsibilities(X, *model)` passes on the three parts. `groups_from` returns three as well, and only the first one needs a correction.

</details>

## Theory

### What is being maximized

A row with a label contributes the probability of the row *and* its class, $\ln \pi_y\, p(x \mid y)$. One without a label contributes the probability of the row alone, summed over the classes, $\ln \sum_k \pi_k\, p(x \mid k)$. With the weight $\lambda$ for the second kind, the total is

$$\sum_{\text{with label}} \ln \pi_{y_n}\, p(x_n \mid y_n) + \lambda \sum_{\text{without}} \ln \sum_k \pi_k\, p(x_n \mid k)$$

EM climbs this as it climbs the [usual one](unsupervised-em-algorithm), and it can never fall.

### Why it can do harm

With 20 labels and 680 rows without, the second sum has 34 times as many terms. It asks only one thing: do the groups describe the cloud of points well? In the second example there are three heaps and only two groups. The best description is one group for the strangers, and one for both classes together. The labels say something else, and are outvoted.

So the rows without labels help as far as the assumption "each class is one heap, and there is nothing else" is true. If it is false, *more* of them make it worse. With labels alone this cannot happen.

## Explanation

The weight is the brake. In the second example, a weight of 0.01 leaves the decision to the labels, and 1.0 turns the model into a coin. One chooses it with [cross-validation](evaluation-splitting-and-resampling) on the labeled rows, and one always compares with the model that has seen only these. If the rows without labels do not help there, leave them out.

A label overrides the model, also when the model is quite sure of the opposite. If labels can be wrong, that is too strict. Then one gives them 0.95 and spreads the rest.

This was a success in the sorting of texts around the year 2000: with 20 labeled documents and 10,000 others, half of the errors disappeared. The weight was part of the recipe.

## Afterwards

<details>
<summary>What does EM do differently with rows that have a label?</summary>

It does not ask to which group they belong. They count for their class with 1 and for all others with 0.

</details>

<details>
<summary>When do rows without labels make a model worse?</summary>

When the heaps of the data are not the classes, for example because rows of neither class are among them. The many rows without labels then pull the groups to the heaps, against the few labels.

</details>

<details>
<summary>How do you protect yourself against that?</summary>

Let rows without labels count less, and compare on held-back labels with a model that has not seen them at all.

</details>
