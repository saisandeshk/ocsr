---
name: dl-graph-gat
title: Neighbors that count differently (graph attention, GAT)
tags: [graphs, graph-neural-networks, attention]
difficulty: Advanced
---

## Statement

In a graph convolution, how much a neighbor counts is fixed by the number of edges. A graph attention network (GAT) learns it: a score for each pair of neighbors, and a softmax over the neighbors of each node. The famous formula for the score has a flaw that was noticed only years later. You write both, the original and the repaired one (GATv2).

`H`, $(N, D)$, has the features of the nodes, and $h_i$ is a row of it. $[a, b]$ puts two vectors one after the other, and LeakyReLU is $x$ for $x > 0$ and $0.2\,x$ otherwise. Write three functions:

- `gat_scores(H, W, a)` returns the scores $e_{ij}$, $(N, N)$, with `W` as $(D, M)$ and `a` as $(2M,)$:

$$e_{ij} = \text{LeakyReLU}\big([h_i W,\; h_j W] \cdot a\big)$$

- `gatv2_scores(H, W, a)` does the same with `W` as $(2D, M)$ and `a` as $(M,)$:

$$e_{ij} = \text{LeakyReLU}\big([h_i,\; h_j]\, W\big) \cdot a$$

- `attend(values, scores, A)` returns a pair. First, $\alpha$, $(N, N)$: the softmax of each row of the scores, over the neighbors of $i$ and $i$ itself, and 0 elsewhere. Then the new features $\alpha V$, $(N, M)$, for `values` $V$, $(N, M)$. `A`, $(N, N)$, is the matrix of the graph.

### Example

Five people at one table. Each has a number, and looks for somebody with another number. A row of `H` is (what I look for, what I have). The weights of GATv2 are set by hand to $-|\text{looked for} - \text{had}|$. The weights of GAT are drawn a thousand times, to see what is possible.

```python
H = np.array([[3, 1], [5, 2], [1, 3], [2, 4], [4, 5]], dtype=float)
A = np.ones((5, 5)) - np.eye(5)
W = np.array([[1, -1], [0, 0], [0, 0], [-1, 1]], dtype=float)
alpha, _ = attend(H, gatv2_scores(H, W, np.array([-9.0, -9.0])), A)
print("GATv2 looks at", alpha.argmax(axis=1), "with", alpha.max(axis=1).round(2))
rng, most = np.random.default_rng(0), 0
for _ in range(1000):
    scores = gat_scores(H, rng.normal(size=(2, 4)), rng.normal(size=8))
    alpha, _ = attend(H, scores, A)
    most = max(most, len(set(alpha.argmax(axis=1))))
print("GAT: different favorites at one table, at most", most)
```

```text output
GATv2 looks at [2 4 0 1 3] with [1. 1. 1. 1. 1.]
GAT: different favorites at one table, at most 1
```

GATv2 finds the right person for everybody. With GAT, all five look at the same one, whatever the weights are.

### Rules

- `A` is symmetric and has zeros on the diagonal. The edge of each node to itself is added by `attend`.
- A node without neighbors attends to itself with weight 1.
- Scores can be large, such as 1,000 or $-1000$. The result has no `nan`.

### Hints

<details>
<summary>Hint 1: all pairs without a loop</summary>

A product with a row that is made of two halves is a sum of two products. So $[h_i W, h_j W] \cdot a$ is one number that depends on $i$ plus one that depends on $j$. Two arrays of shape $(N, 1)$ and $(1, N)$ add up to a table $(N, N)$. For GATv2 it is the same with vectors: $(N, 1, M)$ and $(1, N, M)$.

</details>

<details>
<summary>Hint 2: a softmax over some of the entries</summary>

Set the scores of all others to $-\infty$ before the softmax. Then subtract the largest score of each row, so that nothing gets too large for the exponential function.

</details>

## Theory

### Why everybody looks at the same neighbor

Split $a$ into two halves. In GAT, the score is $\text{LeakyReLU}(s_i + t_j)$, with $s_i = h_i W \cdot a_1$ and $t_j = h_j W \cdot a_2$. LeakyReLU grows with its input. So for every $i$, the largest score belongs to the $j$ with the largest $t_j$, and $s_i$ has no say in it. All nodes rank their neighbors in the same order. This is called *static* attention. The node $i$ can only decide how strongly the order counts.

In GATv2, the LeakyReLU stands before the product with $a$. The score is then a small network of the pair $(h_i, h_j)$, and with enough width such a network can represent any continuous function of a pair. The example uses two units for an absolute value: $\text{LeakyReLU}(u) + \text{LeakyReLU}(-u) = 0.8\,|u|$.

## Explanation

The original paper had a reason for the first form: it is cheap. $s$ and $t$ are $N$ numbers each, and the edges only add two of them. Its layer works well in many benchmarks, where some neighbors are more useful than others for everybody. But a question such as "which of my neighbors fits me?" cannot be answered with it. GATv2 costs little more, and was proposed as a replacement.

In a real network, the values are $H W$, several heads work side by side and their results are put next to each other, and only the existing edges are computed instead of the whole table.

The difference to the attention in a transformer is small. There, the score is a [product of a query and a key](seq-attention-scaled-dot-product), which can rank differently for each query. And the graph is complete: everybody is a neighbor of everybody. So a transformer is a network on a graph with all edges, and a GAT is an attention whose mask is the graph.

## Afterwards

<details>
<summary>What is static attention?</summary>

All nodes rank their neighbors in the same order. The scores depend on the node that asks only through a shift, which does not change the order.

</details>

<details>
<summary>What does GATv2 change?</summary>

Only the order of two steps. The LeakyReLU comes before the product with $a$ instead of after it. This makes the score a network with one hidden layer, in which both nodes can interact.

</details>

<details>
<summary>What is the graph for in this kind of attention?</summary>

It is the mask. A node attends to its neighbors and itself, and all other weights are 0.

</details>
