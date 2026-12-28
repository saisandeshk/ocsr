---
name: dl-graph-chebyshev
title: A filter that looks K steps far (Chebyshev graph convolution)
tags: [graphs, graph-neural-networks, linear-algebra]
difficulty: Advanced
---

## Statement

On a picture, a filter can blur or sharpen, because "slow" and "fast" changes have a meaning there. On a graph, the eigenvectors of its Laplacian take over this role: those with small eigenvalues change little from neighbor to neighbor, those with large ones a lot. A filter multiplies each of them by a number of its own. But finding all eigenvectors of a graph with a million nodes is out of reach. A polynomial does the same without them.

`A`, $(N, N)$, is the symmetric matrix of a graph, and $d_i$ is the sum of row $i$. Write two functions:

- `scaled_laplacian(A)` returns $\tilde L$, $(N, N)$, with all eigenvalues between $-1$ and 1. $\lambda_\text{max}$ is the largest eigenvalue of $L$:

$$L_{ij} = I_{ij} - \frac{A_{ij}}{\sqrt{d_i d_j}} \qquad \tilde L = \frac{2}{\lambda_\text{max}} L - I$$

- `chebyshev_conv(X, L, W)` filters the features `X`, $(N, C_\text{in})$, with $K + 1$ matrices of weights, `W`, $(K + 1, C_\text{in}, C_\text{out})$. `L` is $\tilde L$. The result is $(N, C_\text{out})$:

$$\text{out} = \sum_{k=0}^{K} T_k(\tilde L)\, X\, W_k$$

The $T_k$ are the Chebyshev polynomials: $T_0(x) = 1$, $T_1(x) = x$, and $T_k(x) = 2x\,T_{k-1}(x) - T_{k-2}(x)$.

Never multiply two matrices of $(N, N)$ with each other.

### Example

Twelve nodes in a ring, and a pulse at node 0. Heat spreads from there, which multiplies the part of eigenvalue $\lambda$ by $e^{-3\lambda}$. Once this is computed exactly, with all eigenvectors, and then with polynomials of a growing degree.

```python
A = np.roll(np.eye(12), 1, axis=0) + np.roll(np.eye(12), -1, axis=0)
L, pulse = scaled_laplacian(A), np.eye(12)[:, :1]
values, vectors = np.linalg.eigh(L)
heat = lambda v: np.exp(-3 * (v + 1))
exact = vectors @ (heat(values)[:, None] * (vectors.T @ pulse))
for K in (1, 2, 4, 8):
    W = np.polynomial.chebyshev.chebinterpolate(heat, K).reshape(-1, 1, 1)
    out = chebyshev_conv(pulse, L, W)
    print(f"K = {K}: off by {np.abs(out - exact).max():.0e},",
          f"{(np.abs(out) > 1e-12).sum()} nodes reached")
```

```text output
K = 1: off by 1e-01, 3 nodes reached
K = 2: off by 5e-02, 5 nodes reached
K = 4: off by 5e-03, 9 nodes reached
K = 8: off by 7e-06, 12 nodes reached
```

### Rules

- Every node has at least one neighbor, and the graph has at least one edge.
- `W` can have a single matrix. Then $K = 0$, and each node is looked at alone.
- `eigvalsh` is allowed for $\lambda_\text{max}$, and for nothing else.

### Hints

<details>
<summary>Hint 1: from vector to vector</summary>

Let $Z_k = T_k(\tilde L) X$. Multiply the rule for $T_k$ by $X$ from the right: $Z_k = 2 \tilde L Z_{k-1} - Z_{k-2}$. Only the last two are needed.

</details>

<details>
<summary>Hint 2: the start</summary>

$Z_0 = X$ and $Z_1 = \tilde L X$. The rule for $T_k$ holds from $k = 2$ on.

</details>

## Theory

### Why a polynomial of the matrix is a filter

Let $\tilde L = U \Lambda U^T$, with the eigenvectors as the columns of $U$. In a power, the inner factors cancel: $\tilde L^2 = U \Lambda U^T U \Lambda U^T = U \Lambda^2 U^T$. So for any polynomial $g$

$$g(\tilde L)\, x = U\, g(\Lambda)\, U^T x$$

The right side is the filter: split $x$ into eigenvectors, multiply each part by $g(\lambda)$, put it together again. The left side gives the same with $K$ products of the matrix and a vector, and no eigenvector at all.

The entry $(i, j)$ of $\tilde L^k$ can only differ from 0 if a path of at most $k$ edges leads from $j$ to $i$. So a filter of degree $K$ sees exactly $K$ edges far. For a ring of 12, a degree of 2 reaches 5 nodes.

### Why Chebyshev, and why the scaling?

The powers $1, x, x^2, x^3, \dots$ become more and more alike on $[-1, 1]$, so their weights are hard to learn. The Chebyshev polynomials are $T_k(\cos \theta) = \cos(k \theta)$. They all stay between $-1$ and 1 and are as different from each other as waves are. Outside of $[-1, 1]$ they grow fast: $T_{10}(2)$ is 262,087. The eigenvalues of $L$ lie between 0 and 2, so without the scaling they would be outside.

## Explanation

The graph can have a million nodes. As long as each has few neighbors, $\tilde L$ is almost empty, and one product costs as much as there are edges. The filter then costs $K$ times this. Real programs keep $\tilde L$ as a sparse matrix, and nothing else in the code changes.

The weights do not belong to a node or to an eigenvector, only to a distance. So the filter that was learned on one graph can be used on another.

Set $K = 1$ and $\lambda_\text{max} = 2$. Then $\tilde L = L - I$ is the matrix with $-A_{ij} / \sqrt{d_i d_j}$. With one shared weight, $W_0 = -W_1$, what is left is $I$ plus the normalized matrix of the graph, times one matrix of weights. Up to how it divides, this is the [GCN](dl-graph-gcn). It gave up long filters and stacks several short ones instead, with something nonlinear between them.

## Afterwards

<details>
<summary>How can one filter by eigenvalues without knowing the eigenvectors?</summary>

A polynomial of the matrix has the same eigenvectors, and its eigenvalues are the polynomial of the old ones. To apply it, one needs only products of the matrix with a vector.

</details>

<details>
<summary>How far does a filter of degree K see?</summary>

$K$ edges. Each product with the Laplacian moves values along one edge.

</details>

<details>
<summary>Why must the eigenvalues lie between -1 and 1?</summary>

There, all Chebyshev polynomials stay between $-1$ and 1. Outside, they grow quickly with the degree, and the result is ruled by the largest eigenvalue.

</details>
