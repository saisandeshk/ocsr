---
name: classification-softmax-cce
title: More than two answers
tags: [machine-learning, softmax, loss]
difficulty: Beginner
---

## Statement

With two classes, one probability is enough. With ten kinds of digits, a model gives ten scores for each image, and they have to become ten probabilities that add up to 1. *Softmax* does this, row by row:

$$p_{nk} = \frac{e^{z_{nk}}}{\sum_j e^{z_{nj}}}$$

The loss is the same question as with [two classes](classification-bce-loss): which probability did the model give to the right answer? With $y_n$ as the number of the right class,

$$\text{loss} = -\frac{1}{N} \sum_n \ln p_{n,\, y_n}$$

Write both functions:

- `softmax(Z)` takes the scores $(N, K)$ and returns the probabilities in the same shape.
- `cce_loss(P, y_indices)` takes the probabilities $(N, K)$ and the right classes $(N,)$, whole numbers from 0 to $K - 1$, and returns the mean loss as a `float`.

### Example

Two images, three classes. For the first the model is right, and rather sure. For the second it likes class 0, but the answer is 2.

```python
P = softmax(np.array([[2.0, 0.0, 0.0], [1.0, 0.0, 0.0]]))
print(P.round(3))
print(round(cce_loss(P, np.array([0, 2])), 3))
```

```text output
[[0.787 0.107 0.107]
 [0.576 0.212 0.212]]
0.895
```

### Rules

- Scores of any size are fine. With `[1000, 0]` the probabilities are 1 and 0, without a warning or a `nan`.
- For the logarithm, take a probability below $10^{-12}$ as $10^{-12}$, so that the loss is always finite.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: large scores</summary>

$e^{1000}$ is too large for a float. If you subtract the same number from all scores of a row, the probabilities stay as they are. Which number makes every exponent 0 or less?

</details>

<details>
<summary>Hint 2: a sum for each row</summary>

`sum(axis=1)` has the shape $(N,)$ and does not line up with $(N, K)$. `keepdims=True` leaves an axis of length 1.

</details>

<details>
<summary>Hint 3: one number from each row</summary>

`P[:, y_indices]` takes whole columns, for all rows. You want from row 0 the column `y[0]`, from row 1 the column `y[1]`, and so on. NumPy pairs two lists of indexes if you give it both.

</details>

## Theory

### Two classes are a special case

With the two scores $0$ and $z$, softmax gives the second class $\frac{e^z}{1 + e^z}$, which is the [sigmoid](classification-sigmoid) of $z$. More generally, only the differences between scores count. So softmax with two classes and the sigmoid are the same model, written in two ways.

### What to expect at the start

A model that knows nothing gives every class $\frac{1}{K}$, and its loss is $\ln K$: 2.30 for ten classes, 6.91 for a thousand. It is worth looking at the loss before the first step. If it is far above this number, the model does not start ignorant but sure of something wrong, and mostly the scores are too large.

## Explanation

`P[np.arange(N), y_indices]` pairs the row numbers with the class numbers and picks $N$ values. `P[:, y_indices]` has the shape $(N, N)$, and its mean is a plausible number that measures nothing: the probability that each image gives to the classes of all others.

Libraries join the two functions into one, because the logarithm and the exponential cancel: $\ln p_k = z_k - \ln \sum_j e^{z_j}$. No limit is needed then, and no digits are lost. `torch.nn.functional.cross_entropy` takes the scores and does the softmax itself. Whoever passes probabilities to it gets a model that learns badly, and no error message.

## Afterwards

<details>
<summary>What is the loss of a classifier with ten classes that has not learned anything yet?</summary>

$\ln 10$, about 2.3, since it gives each class one tenth.

</details>

<details>
<summary>What does `P[:, y]` give, and what does `P[np.arange(N), y]`?</summary>

The first one takes the columns `y` for all rows, a table of the shape (N, N). The second one takes one value from each row, the one in column `y[n]`.

</details>

<details>
<summary>What do you pass to `torch.nn.functional.cross_entropy`, scores or probabilities?</summary>

Scores. It does the softmax itself, in a form that loses no digits.

</details>
