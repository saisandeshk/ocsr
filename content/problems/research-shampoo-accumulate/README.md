---
name: research-shampoo-accumulate
title: An optimizer that knows directions
tags: [optimization, linear-algebra, training]
difficulty: Advanced
---

## Statement

[Adam](dl-training-adam-full-update) notes for every single weight how large its gradients have been, and takes smaller steps where they were large. But a weight is rarely alone. If the gradients of a whole matrix always come from the same direction, a direction that runs across all rows, Adam sees a hundred small numbers and not the one pattern behind them.

*Shampoo* keeps books about directions. For a weight matrix $W$, $(m, n)$, with the gradients $G_1, G_2, \dots$ it adds up two square matrices, one for the rows and one for the columns:

$$L_t = L_{t-1} + G_t G_t^\top \qquad\qquad R_t = R_{t-1} + G_t^\top G_t$$

and corrects the gradient from both sides:

$$W \leftarrow W - \eta\; L_t^{-1/4}\; G_t\; R_t^{-1/4}$$

- `start(shape, eps=1e-4)` returns the state for a matrix of this shape, the pair $(L_0, R_0)$: $\varepsilon$ times the unit matrix, $(m, m)$ and $(n, n)$.
- `shampoo_step(W, G, state, lr)` returns the new `W` and the new state.
- `lopsided(G, state)` returns two numbers: the largest singular value of a matrix divided by its smallest, for the gradient $G$ itself and for the corrected one, with a state that has already taken in $G$. The state is not changed by this.

`matrix_power(S, p)` is there for you. It is the solution of [the fourth root of a matrix](research-shampoo-inverse-root).

### Example

A gradient whose strongest direction is a thousand times as strong as its weakest. After one step, both count the same.

```python
rng = np.random.default_rng(0)
U, _, Vt = np.linalg.svd(rng.normal(size=(4, 3)), full_matrices=False)
G = U @ np.diag([1000.0, 50.0, 1.0]) @ Vt
W, state = shampoo_step(np.zeros((4, 3)), G, start((4, 3), eps=1e-6), lr=1.0)
print([round(x, 3) for x in lopsided(G, state)])
print(np.abs(W + U @ Vt).max().round(3))
```

```text output
[1000.0, 1.0]
0.0
```

### Rules

- $L$ and $R$ take in the gradient *before* it is corrected.
- The singular values that `lopsided` compares are those of the $\min(m, n)$ directions. $G$ has none that is 0.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two sides, two sizes</summary>

$G G^\top$ is $(m, m)$ and can only stand on the left. $G^\top G$ is $(n, n)$. If the shapes do not fit, the two are swapped.

</details>

<details>
<summary>Hint 2: singular values</summary>

`np.linalg.svd(M, compute_uv=False)` returns the singular values alone, the largest first.

</details>

## Theory

### Why the fourth root

Look at the first step, with $\varepsilon$ close to 0 and $G = U \Sigma V^\top$. Then $L = U \Sigma^2 U^\top$ and $R = V \Sigma^2 V^\top$, and

$$L^{-1/4}\, G\, R^{-1/4} = U \Sigma^{-1/2}\, \Sigma\, \Sigma^{-1/2} V^\top = U V^\top$$

Each side takes away half of the size, and together they take away all of it. With a square root on each side, it would be too much: the weak directions would become the strong ones.

This $U V^\top$ is what [Muon](dl-training-muon) goes along. Muon is Shampoo without a memory of the earlier gradients, computed with products in place of roots.

### And Adagrad?

If one keeps only the diagonals of $L$ and $R$, one gets something close to [Adagrad](dl-training-adagrad), which divides every weight by the root of the sum of its squared gradients. The full matrices also know how rows and columns go together. The price: for a matrix of 4096 by 4096, two more of the same size, and their fourth roots.

## Explanation

The sums only grow, so the steps get smaller and smaller, as with Adagrad. In practice, old gradients are faded out with a factor such as 0.99.

The roots are the expensive part. Real programs compute them every hundred steps and use the old ones in between. The directions of the gradients change slowly enough for that.

In 2024, an optimizer built on Shampoo won a public contest for the fastest training of eight networks, against well-tuned Adam. Since then, such methods have come back into use, in simpler forms.

## Afterwards

<details>
<summary>What does Shampoo remember that Adam does not?</summary>

How the rows and the columns of the gradients go together, as two square matrices. Adam only knows the size of each single number.

</details>

<details>
<summary>What does Shampoo do with a single gradient, if nothing came before it?</summary>

It makes all of its singular values equal to 1 and keeps the directions. That is the step of Muon.

</details>
