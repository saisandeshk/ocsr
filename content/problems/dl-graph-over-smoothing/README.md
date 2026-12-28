---
name: dl-graph-over-smoothing
title: Too many layers make all nodes alike (over-smoothing)
tags: [graphs, graph-neural-networks, linear-algebra]
difficulty: Intermediate
---

## Statement

A network for pictures gets better with fifty layers. A network for graphs often gets worse after three. Each layer averages a node with its neighbors, and an average of averages of averages is the same everywhere. You measure how fast the differences disappear, and try a small change that stops it.

`X`, $(N, D)$, has the features of the nodes, `A`, $(N, N)$, is the symmetric matrix of the graph, and $\hat A$ is the matrix that a [GCN](dl-graph-gcn) multiplies with. `normalize(A)` computes it. Write two functions:

- `propagate(X, A, steps, alpha)` returns the features after $0, 1, \dots, \text{steps}$ rounds in one array, $(\text{steps} + 1, N, D)$. It starts with $H_0 = X$, and in each round

$$H_{t+1} = (1 - \alpha)\, \hat A H_t + \alpha X$$

- `roughness(H, A)` returns one number, the sum over all edges of the squared difference between the two ends. The features $h_i$ are first divided by the root of $\tilde d_i = 1 + \sum_j A_{ij}$:

$$\sum_{\text{edges } (i, j)} A_{ij} \left\lVert \frac{h_i}{\sqrt{\tilde d_i}} - \frac{h_j}{\sqrt{\tilde d_j}} \right\rVert^2$$

### Example

Random features on the graph of a karate club with 34 members. Once with $\alpha = 0$, which is pure averaging, and once with $\alpha = 0.1$, where a tenth of the original comes back in each round.

```python
A = karate_club()
X = np.random.default_rng(0).normal(size=(34, 4))
plain, mixed = propagate(X, A, 64, 0.0), propagate(X, A, 64, 0.1)
for t in (0, 1, 2, 4, 8, 16, 32, 64):
    print(f"{t:2} {roughness(plain[t], A):.1e} {roughness(mixed[t], A):.1e}")
second = np.sort(np.abs(np.linalg.eigvalsh(normalize(A))))[-2]
print("per layer:", round(roughness(plain[64], A) / roughness(plain[63], A), 4))
print("second eigenvalue, squared:", round(second**2, 4))
```

```text output
 0 9.0e+01 9.0e+01
 1 8.3e+00 9.9e+00
 2 1.7e+00 4.1e+00
 4 2.8e-01 2.0e+00
 8 5.8e-02 1.7e+00
16 8.5e-03 1.6e+00
32 2.5e-04 1.6e+00
64 2.2e-07 1.6e+00
per layer: 0.8031
second eigenvalue, squared: 0.8031
```

### Rules

- Each edge counts once in the sum, not once for each direction.
- `alpha` is between 0 and 1. With 1, nothing ever changes.
- `X` stays as it was, and so do the earlier rounds in the array.

### Hints

<details>
<summary>Hint 1: all pairs at once</summary>

With $V$ as the divided features, `V[:, None] - V` is the table of all differences, $(N, N, D)$. Weight the squares with `A` and take half of the sum, since every edge is in the table twice.

</details>

<details>
<summary>Hint 2: what comes back</summary>

It is always the original `X` that is added, not the features of the last round.

</details>

## Theory

### What is left, and how fast the rest goes

$\hat A$ is symmetric, so $X$ can be split into its eigenvectors, and each round multiplies the part of eigenvector $k$ with $\lambda_k$. All $\lambda_k$ are above $-1$ and at most 1. In a connected graph, only one of them is 1, and its eigenvector has the entry $\sqrt{\tilde d_i}$ for node $i$.

So after many rounds, only this part is left: $h_i \approx \sqrt{\tilde d_i} \cdot c$, with the same row $c$ for every node. Everything a node still has of its own is the number of its neighbors. The roughness of this part is exactly 0, because dividing by $\sqrt{\tilde d_i}$ gives $c$ at both ends of every edge. This is why the formula divides.

Written with $\hat A$, the roughness is the sum of $(1 - \lambda_k)$ times the squared part of eigenvector $k$. In a round, each part shrinks by $\lambda_k^2$. So the whole shrinks by at least $\lambda^2$, with $\lambda$ as the second largest eigenvalue in absolute value. For the karate club, $\lambda^2 = 0.80$. After 10 layers, at most 11% is left.

### Why a little of the original is enough

With $\alpha > 0$ there is a state that no longer changes: $H = (1 - \alpha) \hat A H + \alpha X$. Solved for $H$:

$$H = \alpha\, \big(I - (1 - \alpha) \hat A\big)^{-1} X$$

Here eigenvector $k$ is multiplied by $\frac{\alpha}{1 - (1 - \alpha) \lambda_k}$. For $\lambda = 1$ this is 1, for the others less, but never 0. Slow waves are preferred, fast ones are damped, and none is lost.

## Explanation

The first rounds are useful. Averaging removes noise that differs from neighbor to neighbor, and it is the reason why these networks work at all. The harm comes later, when the differences between groups of nodes go as well. In a graph where everybody is close to everybody, this happens within a few layers. In a long chain the second eigenvalue is close to 1, and it takes hundreds.

Real layers also have weights and a ReLU. It has been shown that the differences still go to 0 at such a rate, unless the weights are large enough to work against it.

With the second formula, a node can look far without forgetting itself. It is the idea of "personalized PageRank": a walker goes along the edges, and at each step returns to its start with probability $\alpha$. The nodes that it visits often are the ones that count. In other deep networks, [connections around the layers](research-residual-gradient) serve a similar purpose.

## Afterwards

<details>
<summary>What do all nodes have in common after very many layers of pure averaging?</summary>

Up to a factor, the root of its number of neighbors plus one, each has the same row of features. What was special about a node is gone.

</details>

<details>
<summary>Which number of the graph says how fast this happens?</summary>

The second largest eigenvalue of the normalized matrix, in absolute value. The closer it is to 1, the longer the differences last.

</details>

<details>
<summary>How does adding a part of the original features in each round help?</summary>

The process then ends in a state that still depends on the features of each node. Differences are damped but not lost, whatever the number of rounds.

</details>
