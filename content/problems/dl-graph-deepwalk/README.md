---
name: dl-graph-deepwalk
title: A graph read as a text (DeepWalk)
tags: [graphs, embeddings, random-walks]
difficulty: Intermediate
---

## Statement

A word is known by the words around it, and [a whole theory of word vectors](research-w2v-skipgram-prob) rests on that. DeepWalk uses it for graphs. A walker starts at a node and goes to a random neighbor again and again. The nodes on its way are a "sentence". Nodes that often appear near each other in such sentences get similar vectors.

`A`, $(N, N)$, is the symmetric matrix of a graph, with 1 for an edge and 0 for none. Write two functions:

- `random_walks(A, per_node, length, rng)` returns walks, one in each row, $(N \cdot \text{per\_node}, \text{length})$. The first column is $0, 1, \dots, N-1$, and this `per_node` times. Each next node is one of the neighbors of the last one, all equally likely, picked with `rng`.
- `cooccurrence(walks, window, N)` returns the table $C$, $(N, N)$. $C_{ij}$ counts how often $j$ stands within `window` places before or after $i$ in a walk. Both orders count, so $C$ is symmetric.

`embed(C, D)` is there for you. It turns the table into $D$ numbers for each node, and `karate_club()` returns a graph.

### Example

The karate club again, a graph of 34 members and who met whom outside the lessons. Member 14 knows only two others, 32 and 33. Whose vectors point the same way?

```python
A = karate_club()
walks = random_walks(A, 20, 40, np.random.default_rng(0))
print(walks[14, :12])
E = embed(cooccurrence(walks, 2, 34), 8)
closest = np.argsort(-E @ E[14])[1:6]
for j in closest:
    print(j, "knows", np.flatnonzero(A[j]))
```

```text output
[14 33 18 33 14 32 18 33 18 33  8 33]
22 knows [32 33]
18 knows [32 33]
32 knows [ 2  8 14 15 18 20 22 23 29 30 31 33]
20 knows [32 33]
15 knows [32 33]
```

Members 15, 18, 20 and 22 have never met member 14. But they have the same friends, so the walks go past them in the same places.

### Rules

- Every node has at least one neighbor. A walk may go back at once to where it came from.
- A pair of places in a walk counts even if the same node is at both. Then $C_{ii}$ grows by 2, once for each order.
- Pairs of places in different walks do not count.
- `window` is smaller than the length of a walk.

### Hints

<details>
<summary>Hint 1: a table for each distance</summary>

`walks[:, d:]` and `walks[:, :-d]` are all pairs of places that are $d$ steps apart. Count them for $d = 1, \dots, \text{window}$, and add the transposed table at the end for the other order.

</details>

<details>
<summary>Hint 2: counting pairs</summary>

`np.add.at(C, (a, b), 1)` adds 1 at each pair, and counts a pair that appears several times as often as it appears. `C[a, b] += 1` does not.

</details>

<details>
<summary>Hint 3: a random neighbor</summary>

`np.flatnonzero(A[v])` are the neighbors of `v`, and `rng.choice` picks one of them. A loop over the walks and the steps is fast enough here.

</details>

## Theory

### Where the walker spends the time

Let $d_i$ be the number of neighbors of node $i$, and $M$ the number of edges. If the walker is at $i$ with probability $\pi_i = \frac{d_i}{2M}$, where is it one step later? It gets to $j$ from each neighbor $i$ with probability $\frac{1}{d_i}$, so the probability is

$$\sum_{i \sim j} \frac{d_i}{2M} \cdot \frac{1}{d_i} = \frac{d_j}{2M}$$

This is the same again. So in the long run, the walker is at each node in proportion to its number of neighbors. In the text that the walks write, a few "words" are very frequent and most are rare, as in a real language. The authors of DeepWalk took this as the reason why methods for text work here.

## Explanation

The walks turn a question about graphs into one that already had a good answer. The original feeds them to the program for word vectors, with [guesses of neighbors](research-w2v-skipgram-pairs) and gradient descent. `embed` takes a shorter way to the same goal. It compares each count with what chance would give, takes the logarithm, and looks for the $D$ most important directions with an SVD. For word vectors, both ways are known to aim at nearly the same table.

What makes two nodes similar? Not an edge between them, but the same surroundings. With a window of 2, the friends of friends count as well. A larger window makes the vectors describe larger regions.

The limits are clear, too. There is one vector for each node of this graph. A node that comes later has none, and features of the nodes are not used at all. This is where [GraphSAGE](dl-graph-graphsage) begins. How a walk can be led to stay close or to go far is the subject of [node2vec](dl-graph-node2vec).

## Afterwards

<details>
<summary>How can two nodes get similar vectors without an edge between them?</summary>

Only the surroundings in the walks count. Two nodes with the same neighbors appear in the same places, and never need to meet.

</details>

<details>
<summary>How often does a long walk visit a node?</summary>

In proportion to the number of its neighbors: a share of $d_i / 2M$ of all steps, with $M$ as the number of edges.

</details>

<details>
<summary>What happens to a new node?</summary>

It has no vector. Walks through the new graph and new training are needed, because the method learns one vector for each node and no rule that computes it.

</details>
