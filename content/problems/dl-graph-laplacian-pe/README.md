---
name: dl-graph-laplacian-pe
title: An address for each node (Laplacian eigenvectors)
tags: [graphs, positional-encoding, linear-algebra]
difficulty: Intermediate
---

## Statement

A word in a sentence has a position, and transformers get it as [a row of sines and cosines](research-sinusoidal-positional-encoding). A node of a graph has no first and no last. But the graph has waves of its own: the eigenvectors of its Laplacian. The slowest ones give each node a few numbers that are close for nodes that are close in the graph.

`A`, $(N, N)$, is the symmetric matrix of a graph and $d_i$ the sum of row $i$. The Laplacian is

$$L_{ij} = I_{ij} - \frac{A_{ij}}{\sqrt{d_i d_j}}$$

Write three functions:

- `laplacian_pe(A, k)` returns the positions, $(N, k)$. The columns are the eigenvectors of $L$, each of length 1, in the order of growing eigenvalues. The very first, with eigenvalue 0, is left out.
- `two_sides(A)` cuts the graph in two with the first column of the positions: it returns $(N,)$ booleans, `True` for each node whose number has the same sign as that of node 0.
- `random_signs(pe, rng)` returns the positions with some columns multiplied by $-1$, each with a probability of one half.

`karate_club()` is there for you.

### Example

A karate club of 34 members, with an edge between any two who also met outside the lessons. Then the teacher (node 0) and the president (node 33) fell out, and the club split. The cut uses the friendships before that, and nothing else.

```python
A, club = karate_club()
side = two_sides(A)
print(side.sum(), "members on the side of the teacher")
print("on the wrong side:", np.flatnonzero(side != (club == club[0])))
```

```text output
15 members on the side of the teacher
on the wrong side: [2 8]
```

### Rules

- The graph is connected and has at least two nodes.
- The sign of a column is free: $u$ and $-u$ are both eigenvectors of length 1. The tests accept either.
- If the graph has fewer than $k + 1$ nodes, the missing columns are 0. So graphs of different sizes fit into the same network.
- `rng` is a NumPy generator. `random_signs` changes no number, only whole columns, and leaves `pe` as it was.

### Hints

<details>
<summary>Hint 1: the eigenvectors</summary>

`np.linalg.eigh` is made for symmetric matrices. It returns the eigenvalues in growing order, and the eigenvectors as the columns of a matrix.

</details>

<details>
<summary>Hint 2: comparing signs</summary>

Two numbers have the same sign if their product is positive.

</details>

## Theory

### What a small eigenvalue says

Take any vector $u$ with one number for each node, and let $v_i = u_i / \sqrt{d_i}$. Then

$$u^T L u = \sum_i u_i^2 - \sum_{i,j} \frac{A_{ij} u_i u_j}{\sqrt{d_i d_j}} = \sum_{\text{edges } (i, j)} (v_i - v_j)^2$$

For the second step, write $u_i^2 = d_i v_i^2$ and give each edge of $i$ one of the $d_i$ parts. So $u^T L u$ measures how much $v$ changes along the edges. For an eigenvector of length 1 it is the eigenvalue.

It is 0 if $v$ is the same everywhere. This is the first eigenvector, and it knows nothing but the degrees. The second one changes as little as possible while being at a right angle to the first. So it must have both signs, and it changes its sign where few edges are in the way. This is why it finds the two halves of the club.

### The graph that is a sentence

For $N$ nodes in a chain, column $k$ is $\sqrt{d_i} \cos\!\left(\frac{\pi k i}{N - 1}\right)$, up to its length and sign. These are waves with half a period on the chain, a whole one, one and a half, and so on. So the sines and cosines of a transformer are a special case: they are what this idea gives if the graph is a line.

## Explanation

The first columns say roughly in which part of the graph a node is, and later ones add detail. With them, a transformer can tell apart two nodes that look the same from nearby but are far from each other. Message passing alone cannot: in a long ring where all nodes have the same features, [every node gets the same result](dl-graph-weisfeiler-lehman).

The free sign is a real problem in training. The same graph can have the positions $u$ today and $-u$ tomorrow, depending on the library. A network should give the same answer to both, and flipping the signs at random in every step teaches it so. If an eigenvalue appears twice, as in a ring, it gets worse: any rotation of the two eigenvectors is as good. Some newer networks are built so that signs and rotations cannot matter.

For the split of the club, the cut agrees with what happened for all but two members. Cutting graphs in this way is older than all networks for graphs, and is called spectral clustering.

## Afterwards

<details>
<summary>Why is the first eigenvector left out?</summary>

Its eigenvalue is 0, and its numbers are the square roots of the degrees. It says nothing about where a node is.

</details>

<details>
<summary>Why are the signs flipped at random while training?</summary>

An eigenvector and its negative are equally right, and which one comes out is chance. The network has to learn that both mean the same.

</details>

<details>
<summary>What do these positions become if the graph is a chain?</summary>

Cosine waves, slow ones first. This is close to the positions that transformers use for text.

</details>
