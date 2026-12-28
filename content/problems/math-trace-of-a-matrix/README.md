---
name: math-trace-of-a-matrix
title: The trace of a product, without the product
tags: [linear-algebra, regression]
difficulty: Intermediate
---

## Statement

The *trace* of a square matrix is the sum of its diagonal. It looks like a toy, and turns up where one does not expect it: it counts how many parameters a model really uses. For this one needs the trace of a product of large matrices, and nothing else of the product. Then it would be a waste to calculate it.

Written out, the sum needs no product:

$$\operatorname{tr}(AB) = \sum_i (AB)_{ii} = \sum_i \sum_j A_{ij} B_{ji}$$

One can also read it the other way round, and that gives $\operatorname{tr}(AB) = \operatorname{tr}(BA)$. The two products can have very different sizes: $N \times N$ and $D \times D$.

Write two functions.

- `trace_of_product(A, B)` returns $\operatorname{tr}(AB)$ for $A$ of shape $(N, D)$ and $B$ of shape $(D, N)$, without building an $N \times N$ matrix.
- `parameters_in_use(X, penalty)` answers how many of its $D$ weights a ridge regression uses. Its predictions are $\hat y = H y$ with

$$H = X (X^\top X + \lambda I)^{-1} X^\top$$

and the answer is $\operatorname{tr}(H)$. $X$ has the shape $(N, D)$ with many more rows than columns, and $\lambda$ is `penalty`.

### Example

Fifty columns, but the data come from only five sources with a little noise.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(20_000, 5)) @ rng.normal(size=(5, 50))
X += 0.05 * rng.normal(size=X.shape)
for penalty in (0, 50, 10_000, 1e8):
    print(f"penalty {penalty:11,.0f}: {parameters_in_use(X, penalty):.1f} of 50")
A, B = X, rng.normal(size=(50, 20_000))
print(round(trace_of_product(A, B), 3), round(trace_of_product(B, A), 3))
```

```text output
penalty           0: 50.0 of 50
penalty          50: 27.5 of 50
penalty      10,000: 5.2 of 50
penalty 100,000,000: 0.0 of 50
2.427 2.427
```

### Rules

- With 20,000 rows, an $N \times N$ matrix would need 3 GB. The tests use as many.
- With `penalty=0`, the columns of `X` are independent.
- Neither function changes what is passed in.

### Hints

<details>
<summary>Hint 1: which numbers meet?</summary>

$A_{ij}$ is multiplied with $B_{ji}$, the same place in the transpose of $B$. After that, everything is added.

</details>

<details>
<summary>Hint 2: put the last factor in front</summary>

$\operatorname{tr}(X \cdot M \cdot X^\top) = \operatorname{tr}(M \cdot X^\top X)$, and both $M$ and $X^\top X$ are $D \times D$. `np.linalg.solve(C, G)` is $C^{-1} G$ without an inverse.

</details>

## Theory

### Turning in a circle

In a trace, the last factor may go to the front: $\operatorname{tr}(ABC) = \operatorname{tr}(CAB) = \operatorname{tr}(BCA)$. This is no permission to swap neighbors: $\operatorname{tr}(ACB)$ is something else in general.

It follows that the trace is the sum of the eigenvalues. Write $A = V \Lambda V^{-1}$, move $V^{-1}$ to the front, and only $\Lambda$ is left. It also follows that the trace does not change if one looks at the same thing in other coordinates.

### Why it counts parameters

Without a penalty, $H$ projects onto the space of the columns of $X$. A projection has the eigenvalues 1 and 0, a 1 for each dimension that it keeps. So its trace is $D$: all weights are in use.

With a penalty, each direction $k$ of the data keeps only the share $d_k^2 / (d_k^2 + \lambda)$, with the singular values $d_k$ of $X$. Strong directions keep nearly everything, weak ones nearly nothing, and the trace adds up the shares. In the example, five directions are strong and 45 are noise. With the penalty 10,000 the model has 50 weights and behaves like one with five.

## Explanation

`np.sum(A * B.T)` takes $N \cdot D$ steps. `np.trace(A @ B)` takes $N^2 \cdot D$ and throws away all but the diagonal: 20,000 times as many. `np.einsum("ij,ji->", A, B)` says the same as the formula.

This number of parameters is what information criteria and estimates of the noise need for ridge regression, for splines and for all other methods whose predictions are $H y$. Counting the weights would be wrong for them.

If a matrix is so large that one cannot even write it down, but can multiply it with a vector, the trace can be estimated: $\operatorname{tr}(A)$ is the mean of $z^\top A z$ for random vectors $z$ of $+1$ and $-1$. This is how one looks at the curvature of a network with a billion weights.

## Afterwards

<details>
<summary>How do you calculate the trace of AB without calculating AB?</summary>

Multiply each element of A with the one at the same place in the transpose of B, and add everything up.

</details>

<details>
<summary>What does the trace of the matrix H in y_hat = H y say about a model?</summary>

How many parameters it effectively uses. Without a penalty it is the number of columns, and with one it is less.

</details>
