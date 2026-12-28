---
name: dl-graph-gcn
title: A layer that averages over neighbors (GCN)
tags: [graphs, graph-neural-networks, classification]
difficulty: Intermediate
---

## Statement

Papers cite each other, and for a few of them you know the subject. What are the others about? A graph convolutional network (GCN) answers such questions with a layer that mixes the features of each node with those of its neighbors. What is known about a few nodes spreads along the edges to all others.

`A`, $(N, N)$, is the matrix of the graph: $A_{ij} = A_{ji} = 1$ if there is an edge, 0 if not, and 0 on the diagonal. Write three functions:

- `normalize(A)` adds an edge from each node to itself, $\tilde A = A + I$, and divides by the degrees $\tilde d_i = \sum_j \tilde A_{ij}$. Shape $(N, N)$:

$$\hat A_{ij} = \frac{\tilde A_{ij}}{\sqrt{\tilde d_i\, \tilde d_j}}$$

- `gcn_layer(H, A_hat, W)` returns $\hat A H W$, $(N, D_\text{out})$, for features `H`, $(N, D_\text{in})$, and weights `W`, $(D_\text{in}, D_\text{out})$.
- `gcn_layer_back(grad, H, A_hat, W)` is the way back. `grad`, $(N, D_\text{out})$, is the gradient of the loss with respect to the output of the layer. Return the pair of the gradients with respect to `H` and `W`.

`karate_club()` and `train(A, known)` are there for you. `train` makes a network of two of your layers, with a ReLU between them, learn from a few labeled nodes.

### Example

A karate club of 34 members was observed for three years, with an edge between any two who also met outside the lessons. Then the teacher (node 0) and the president (node 33) fell out, and the club split. The network knows on which side these two were, and nothing about the others.

```python
A, club = karate_club()
scores = train(A, known={0: 0, 33: 1})
guess = scores.argmax(axis=1)
print("right:", (guess == club).sum(), "of", len(club))
print("wrong:", np.flatnonzero(guess != club))
```

```text output
right: 33 of 34
wrong: [8]
```

### Rules

- `A` is symmetric. An edge can have a weight other than 1, and it is used as it is.
- A node without neighbors keeps its own features, so $\hat A_{ii} = 1$ there.
- The layer has no bias and no activation.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: dividing by the roots</summary>

`np.outer(d, d)` is the table of all products $\tilde d_i \tilde d_j$.

</details>

<details>
<summary>Hint 2: the way back is one you know</summary>

With $S = \hat A H$, the layer is $S W$, a [linear layer](dl-core-backward-matmul). First find the gradients with respect to $S$ and $W$, then go from $S$ to $H$ by the same rule.

</details>

## Theory

### Why both degrees, and why the edge to itself?

Row $i$ of $A H$ is the sum over the neighbors of $i$. For a node with 1,000 neighbors this sum is large, for one with two it is small, and after several layers the numbers are far apart. Dividing by $d_i$ turns the sum into a mean.

The symmetric form splits the division between the two ends. A message from $j$ to $i$ is divided by $\sqrt{\tilde d_j}$ as well, so a node that everybody knows says less to each of them. All eigenvalues of $\hat A$ lie above $-1$ and are at most 1. So no number of layers can make the features grow without a limit through $\hat A$ alone.

Without the edge to itself, a node would learn only what its neighbors are, and lose what it is.

## Explanation

The weights `W` are the same for all nodes, as a [convolution](vision-conv-multi-channel) has the same weights for all places. This is why the layer works for a graph of any size.

In the example, the nodes have no features at all. `train` gives each a 1 in a column of its own, so the first layer learns one vector for each member. The loss looks only at nodes 0 and 33. But the scores of node 0 depend on everybody within two edges, so their vectors are learned too, and they in turn change the scores of others two edges away. A classifier that looks at each node alone could learn nothing here about the other 32.

The one mistake is member 8. When the club was studied in 1977, the method used then made only this mistake as well. The member stood closer to the president, but was three weeks away from the exam for the black belt, and that was held by the teacher. This is not in the graph.

The method rests on an assumption: that neighbors are alike. In a graph where neighbors tend to differ, as buyers and sellers do, averaging over them does harm. And with many layers, [all nodes become the same](dl-graph-over-smoothing). Two or three are usual.

## Afterwards

<details>
<summary>Why does a GCN need only a few labels?</summary>

The layers mix each node with its neighbors, so the loss at one labeled node trains the weights with the features of a whole neighborhood. And neighbors get similar scores by construction, whether they have a label or not.

</details>

<details>
<summary>What would be lost without the edge from each node to itself?</summary>

The features of the node itself. After one layer, it would hold only the average of its neighbors.

</details>

<details>
<summary>What does the division by the square roots of both degrees do?</summary>

It keeps the size of the features about the same for nodes with many and with few neighbors, and it makes nodes with many neighbors count less in each of them.

</details>
