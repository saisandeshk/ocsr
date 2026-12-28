---
name: problem-130-autoencoder-reconstruction
title: Eight sensors, two causes (autoencoder)
tags: [deep-learning, autoencoder, anomaly-detection]
difficulty: Intermediate
---

## Statement

A machine has eight sensors. All of them move all the time, because two things change: the load and the temperature. Eight numbers, and two would do. How does one find this out without being told, and what is it good for?

An *autoencoder* is a network that has to repeat its input. That would be no task at all, but in the middle there is a bottleneck of only $k$ numbers, the *code*. So it has to find out how the sensors hang together:

$$\text{code} = X\, W_e, \qquad \hat X = \text{code} \cdot W_d$$

If one sensor breaks, its value no longer fits the others. The network cannot repeat such a row, and the error gives it away.

`X` is $(N, D)$, and each column has the mean 0. The *encoder* $W_e$ is $(D, k)$, the *decoder* $W_d$ is $(k, D)$. The loss is the mean of $(\hat X - X)^2$ over all $N \cdot D$ numbers.

- `autoencoder_grads(X, W_e, W_d)` returns the triple of the loss, a `float`, and the gradients for $W_e$ and $W_d$.
- `train_autoencoder(X, k, steps, lr, rng)` draws $W_e$ as `0.1 * rng.normal(size=(D, k))`, then $W_d$ as `0.1 * rng.normal(size=(k, D))`, and makes `steps` steps of plain gradient descent on both. It returns the pair `(W_e, W_d)`.
- `row_errors(X, W_e, W_d)` returns for each row the *sum* of its squared errors, $(N,)$.

### Example

500 rows from a healthy machine, and then five new ones. In the fourth of them, one sensor has the wrong sign. None of its eight values is unusual by itself.

```python
rng = np.random.default_rng(1)
causes = rng.normal(size=(505, 2))
rows = causes @ rng.normal(size=(2, 8)) + 0.1 * rng.normal(size=(505, 8))
X, new = rows[:500], rows[500:]
new[3, 5] *= -1
for k in (1, 2, 3):
    W_e, W_d = train_autoencoder(X, k, 2000, 0.1, np.random.default_rng(0))
    loss, _, _ = autoencoder_grads(X, W_e, W_d)
    print(f"code of {k}: loss {loss:.4f}  rows:", end=" ")
    print(*row_errors(new, W_e, W_d).round(2))
```

```text output
code of 1: loss 0.5781  rows: 3.08 1.95 30.68 38.81 0.55
code of 2: loss 0.0076  rows: 0.04 0.08 0.05 36.04 0.06
code of 3: loss 0.0074  rows: 0.04 0.07 0.04 35.66 0.06
```

From one number to two, the loss falls to almost nothing. A third one hardly helps: there are two causes.

### Rules

- The gradients are computed for both matrices before either of them changes.
- With `steps=0`, the drawn matrices come back.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a network of two layers</summary>

There is no bend and no bias in it. Start with the gradient of the loss with respect to $\hat X$, and go back through [one matrix product](dl-core-backward-matmul) after the other.

</details>

<details>
<summary>Hint 2: shapes as a guide</summary>

The gradient for $W_d$ has the shape $(k, D)$. You have the code, $(N, k)$, and the errors, $(N, D)$. There is only one way to put them together. And for $W_e$?

</details>

## Theory

### What it learns

$\hat X = X W_e W_d$ is a product with a matrix of rank $k$ at most. Among all of them, the best one is known: it projects onto the $k$ directions in which the data spread most, those of [PCA](unsupervised-pca-projection). The training finds the same plane and the same error, by small steps.

It does not find the same axes. If $M$ is any invertible matrix, then $W_e M$ and $M^{-1} W_d$ make the same $\hat X$. So the code of an autoencoder is one of many possible ones, and its first number does not mean "load".

### Why the bottleneck

Without it, $k = D$, the best solution is $W_e W_d = I$. The network copies, has the loss 0, and has learned nothing. A broken sensor would be copied as faithfully as a healthy one. The squeeze is what makes the error tell something.

## Explanation

For a linear network one would take PCA. The gradient descent becomes worthwhile when bends come in between: then the data may lie on a curved surface, and the code follows it.

The row errors use the sum over the sensors and the loss a mean over everything. The errors of single rows say nothing by themselves. One compares them with the errors of healthy rows and sets the alarm, for instance, where one in a thousand of them would be.

The alarm hangs on the size of the code. If it is too small, healthy rows have large errors too, and the broken one hides among them. If it is too large, the broken row can be copied.

The same squeeze in other clothes: a [sparse autoencoder](lm-sparse-autoencoder) has more numbers in the middle than at the ends, but only a few may be used at once. A variational one adds noise to the code. A masked one hides parts of the input and has to fill them in, and this is how [BERT](lm-masked-token-corruption) learns.

## Afterwards

<details>
<summary>What does an autoencoder learn, and what forces it to?</summary>

To repeat its input. The middle has fewer numbers than the input, so it has to find out what the columns have in common.

</details>

<details>
<summary>How does one find broken rows with an autoencoder?</summary>

It is trained on healthy ones. A row that does not follow their pattern cannot be repeated, and has a large error.

</details>

<details>
<summary>A linear autoencoder with $k$ numbers in the middle: which known method finds the same?</summary>

PCA with $k$ directions. The plane and the error are the same, the axes within the plane need not be.

</details>
