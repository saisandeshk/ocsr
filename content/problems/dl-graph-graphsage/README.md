---
name: dl-graph-graphsage
title: Ask only a few neighbors (GraphSAGE)
tags: [graphs, graph-neural-networks, sampling]
difficulty: Intermediate
---

## Statement

In a network of a billion people, a layer that goes over the whole graph is out of reach. Often you need the features of a single person only. But that person has a thousand friends, each of them a thousand more, and two layers would read a million rows. GraphSAGE asks a few neighbors, picked at random. The work is then the same for every node, however large the graph is.

The graph is given by two functions, as if it were stored in a database: `features(v)` returns the features of node $v$, $(D,)$, and `neighbors(v)` the numbers of its neighbors, an array of any length. Write:

- `sample(options, size, rng)` returns `size` different entries of the array `options`, picked at random with `rng`, all equally likely. If there are not more than `size`, it returns all of them.
- `embed(node, features, neighbors, weights, sizes, rng)` returns the features of one node after all layers. For the layers $k = 1, \dots, K$, with $h_v^0$ as the plain features of $v$:

$$h_v^k = \text{ReLU}\!\left(\big[\,h_v^{k-1},\; \text{mean}_{u \in S}\; h_u^{k-1}\,\big]\, W_k\right)$$

$S$ is a new sample of `sizes[k-1]` neighbors of $v$, $W_k$ is `weights[k-1]`, and $[a, b]$ puts two vectors one after the other. So `weights[k-1]` is $(2 D_{k-1}, D_k)$.

### Example

A network with a billion members in a circle. Each knows the 500 on both sides. The members have one feature: a 1 for every third of them, and 0 for the others. The weights are such that both layers average a node with its neighbors. With all neighbors, member 7 would get 0.25, and 1,002,001 rows would be read. With samples, each of 50 tries gives another result.

```python
N = 10**9
neighbors = lambda v: (v + np.r_[-500:0, 1:501]) % N
read = []
features = lambda v: read.append(v) or np.array([float(v % 3 == 0)])
layers = [np.array([[0.5], [0.5]])] * 2
rng = np.random.default_rng(0)
for sizes in ([5, 5], [25, 10], [25, 40]):
    read.clear()
    got = [embed(7, features, neighbors, layers, sizes, rng) for _ in range(50)]
    result = f"{np.mean(got):.2f} ± {np.std(got):.2f}"
    print(f"{sizes} {result}, {len(read) // 50} rows read")
```

```text output
[5, 5] 0.24 ± 0.07, 36 rows read
[25, 10] 0.25 ± 0.05, 286 rows read
[25, 40] 0.25 ± 0.03, 1066 rows read
```

### Rules

- A node without neighbors has zeros in the place of the mean.
- The node itself always counts, in the first half of the row, and is never replaced by a sample.
- Each time a node needs its neighbors, a new sample is drawn.
- With an empty list of weights, the result is `features(node)`.

### Hints

<details>
<summary>Hint 1: from the top down</summary>

To know a node after $K$ layers, you need it and a few neighbors after $K - 1$ layers. That is the same question with one layer less, so `embed` can call itself with `weights[:-1]` and `sizes[:-1]`.

</details>

<details>
<summary>Hint 2: without repetition</summary>

`rng.choice(options, size, replace=False)` picks different entries. It fails if there are fewer than `size`.

</details>

## Theory

### What the work depends on

Let the last layer ask $s_K$ neighbors. For the node itself and each of them, the layer below is needed, so $1 + s_K$ results. Each of these needs $1 + s_{K-1}$ results from below, and so on. In all, at most

$$(1 + s_1)(1 + s_2) \cdots (1 + s_K)$$

rows of features are read. Neither the number of nodes nor the number of neighbors appears in it. But the number of layers is in the exponent, which is why two layers are usual here.

### Why a sample is good enough

If all neighbors are equally likely, the mean of a sample is right on average. Its error shrinks like $1 / \sqrt{s}$. With 25 instead of 5 neighbors, the work of a layer grows by about five and the error is a bit less than half as large. After a ReLU, being right on average no longer holds exactly, since the mean of a bent function is not the bent mean. In practice the small samples also act as noise that keeps the network from learning the training data by heart.

## Explanation

The name stands for "sample and aggregate". There is a second idea in it, and it is as important. Earlier methods such as [DeepWalk](dl-graph-deepwalk) learn one vector for each node, so somebody who joins tomorrow has none. Here only the matrices $W_k$ are learned, and they turn the features of any node and its neighbors into a vector. A new member gets theirs at once, without any training.

The node and its neighbors have weights of their own, because they stand in different halves of the row. A [GCN](dl-graph-gcn) mixes them into one sum first and cannot treat them differently any more. The paper also scales each $h_v^k$ to the length 1.

In real programs, the recursion is replaced by lists. For a whole batch of nodes, one first collects from the top down which nodes are needed, and then computes from the bottom up, so that a node that is needed twice is read once.

## Afterwards

<details>
<summary>How many rows are read for two layers with samples of 10 and 25?</summary>

At most $11 \cdot 26 = 286$, for any size of the graph and any number of neighbors.

</details>

<details>
<summary>Why can GraphSAGE handle a node that was not there during training?</summary>

It has not learned a vector for each node, but matrices that compute one from the features of a node and its neighbors.

</details>

<details>
<summary>Why are networks of this kind not deep?</summary>

The number of rows is multiplied by $1 + s$ with every layer. Four layers with samples of 25 would already read more than 450,000.

</details>
