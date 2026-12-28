---
name: dl-training-muon
title: The same step in every direction
tags: [optimization, linear-algebra, training]
difficulty: Advanced
---

## Statement

The gradient of a weight matrix is usually lopsided. In a few directions it is large, and in most it is tiny. A plain step moves the matrix far along the few and hardly at all along the others, although something could be learned there too. *Muon* keeps the directions of the gradient and makes all of them equally strong. Several of the largest open models of 2025 were trained with it.

In the language of the [singular value decomposition](math-svd): the gradient is $U \Sigma V^\top$, and one wants to go along $U V^\top$, with all singular values set to 1. Computing the decomposition would be slow on a graphics card. There is a way with a few matrix products only. Divide the matrix by its Frobenius norm, the root of the sum of all squares, and then repeat

$$X \leftarrow a\,X + b\,(X X^\top)\, X + c\,(X X^\top)^2\, X \qquad a = 3.4445,\; b = -4.775,\; c = 2.0315$$

After five rounds, all singular values lie between about 0.7 and 1.2. That is close enough.

- `orthogonalize(M, rounds=5)` returns this matrix for `M`, $(m, n)$. A matrix of zeros stays as it is.
- `muon_step(W, grad, buffer, lr=0.02, momentum=0.95)` first updates the buffer to `momentum` times the old one plus the gradient, then makes the buffer orthogonal, and moves `W` against it by `lr` times the result. It returns the new `W` and the new buffer (the one before it was made orthogonal).

### Example

A gradient with singular values from 100 down to 1. Afterwards, all four directions count nearly the same.

```python
rng = np.random.default_rng(0)
U, _, Vt = np.linalg.svd(rng.normal(size=(6, 4)), full_matrices=False)
grad = U @ np.diag([100.0, 30.0, 5.0, 1.0]) @ Vt
for rounds in (0, 2, 5):
    X = orthogonalize(grad, rounds)
    print(rounds, np.linalg.svd(X, compute_uv=False).round(2), end="  ")
    print("distance to U V:", round(np.linalg.norm(X - U @ Vt), 2))
```

```text output
0 [0.96 0.29 0.05 0.01]  distance to U V: 1.55
2 [1.06 0.85 0.54 0.11]  distance to U V: 1.01
5 [0.94 0.76 0.75 0.68]  distance to U V: 0.47
```

### Rules

- `M` can be wide or tall. The result has the same shape.
- With 0 rounds, only the division by the norm is done.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which product comes first</summary>

$(XX^\top) X$ and $X (X^\top X)$ are the same matrix. Which of the two square matrices is smaller, for a tall and for a wide one?

</details>

<details>
<summary>Hint 2: what one round does</summary>

Compute $S = X X^\top$ once. Then every term is $X$ with zero, one or two factors $S$ in front.

</details>

## Theory

### Why products change only the singular values

Put $X = U \Sigma V^\top$ into $X X^\top X$. Since $V^\top V = 1$ and $U^\top U = 1$, what comes out is $U \Sigma^3 V^\top$. The directions stay, and each singular value $\sigma$ is replaced by its third power. So one round does this to every singular value by itself:

$$\sigma \leftarrow a\,\sigma + b\,\sigma^3 + c\,\sigma^5$$

A small $\sigma$ is multiplied by about 3.44, so it grows quickly. Near 1, the function goes up and down a little and keeps the values close to 1. The three numbers were chosen to lift small values as fast as possible, not to arrive exactly at 1.

### Why the division at the start

The Frobenius norm is at least as large as the largest singular value. After dividing, all of them are between 0 and 1, where the polynomial behaves. A value of 2 would be thrown to 34 in one round, and then away.

## Explanation

Why should equal steps be better? The gradient of a matrix in a network is a sum of few strong patterns that are common in the data, and many weak ones that are rare. The strong ones are soon learned. [Adam](dl-training-adam-full-update) evens out the sizes of single numbers, and knows nothing of directions that run across many of them. Muon evens out exactly these.

It is made for matrices. Biases, norms and the table of word vectors are left to Adam in the same training.

The buffer has to be kept as it was before the orthogonalizing. If the result were stored, the gradients of later steps would be added to something of another size.

A step of Muon moves the weights by about the same amount every time, whatever the gradient is. So the learning rate alone says how far, and it has to fall towards the end of the training.

## Afterwards

<details>
<summary>What does Muon do with the gradient of a weight matrix?</summary>

It keeps its directions and makes all singular values about equal to 1. So weak directions get steps as large as strong ones.

</details>

<details>
<summary>How can the singular values of a matrix be changed with matrix products alone?</summary>

X X^T X has the same directions and the third powers of the singular values. A polynomial of such products changes every singular value by the same rule.

</details>
