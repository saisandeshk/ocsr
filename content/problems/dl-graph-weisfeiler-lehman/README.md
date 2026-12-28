---
name: dl-graph-weisfeiler-lehman
title: Colors that tell graphs apart, up to a point (Weisfeiler-Lehman)
tags: [graphs, graph-neural-networks, algorithms]
difficulty: Intermediate
---

## Statement

Are two drawings the same graph, with the nodes only named differently? Nobody knows a fast method that is always right. But a simple one from 1968 is right most of the time. All nodes start with the same color. In each round, nodes that have the same color but different surroundings get different ones. If the two graphs end with different counts of colors, they are different graphs.

`A`, $(N, N)$, is the symmetric matrix of a graph with 1 for an edge and 0 for none. Colors are whole numbers. Write three functions:

- `refine(A, colors)` does one round and returns the new colors, $(N,)$. The *signature* of a node is its color together with the sorted list of the colors of its neighbors. Sort all different signatures. The new color of a node is the place of its signature in this order, from 0.
- `stable_colors(A)` starts with color 0 for all nodes and repeats `refine` until the number of colors no longer grows. It returns the colors, $(N,)$.
- `told_apart(A, B)` is `True` if the method finds that two graphs are different: some color appears in one of them more often than in the other.

`graph(N, edges)` is there for you and makes the matrix.

### Example

First, the colors of a chain of five nodes. Then three pairs of graphs, all of which are different.

```python
circle = lambda *nodes: list(zip(nodes, nodes[1:] + nodes[:1]))
print(stable_colors(graph(5, [(0, 1), (1, 2), (2, 3), (3, 4)])))
chain, star = [(0, 1), (1, 2), (2, 3)], [(0, 1), (0, 2), (0, 3)]
print("chain, star:", told_apart(graph(4, chain), graph(4, star)))
six, triangles = circle(0, 1, 2, 3, 4, 5), circle(0, 1, 2) + circle(3, 4, 5)
print("one ring of 6, two of 3:", told_apart(graph(6, six), graph(6, triangles)))
decalin = circle(0, 1, 2, 3, 4, 5) + [(5, 6), (6, 7), (7, 8), (8, 9), (9, 4)]
bicyclopentyl = circle(0, 1, 2, 3, 4) + circle(5, 6, 7, 8, 9) + [(0, 5)]
print("two molecules:", told_apart(graph(10, decalin), graph(10, bicyclopentyl)))
```

```text output
[0 1 2 1 0]
chain, star: True
one ring of 6, two of 3: False
two molecules: False
```

### Rules

- Colors can be compared only if they were found together. The color 3 of one graph and the color 3 of another, each refined on its own, can stand for different signatures.
- Two graphs of different sizes are different.
- A round never gives two nodes the same color if they had different ones before.
- With `False`, the graphs can be the same or not. With `True`, they are different for certain.

### Hints

<details>
<summary>Hint 1: signatures that can be sorted</summary>

A pair `(color, tuple of sorted colors)` can be compared, sorted, and used as the key of a dictionary.

</details>

<details>
<summary>Hint 2: two graphs at once</summary>

Put both into one graph of $N_A + N_B$ nodes with no edge between the two parts. Refine this one, and count the colors in each part.

</details>

<details>
<summary>Hint 3: when to stop</summary>

Colors are only ever split. So if a round ends with as many colors as before, it split nothing, and neither will any later one.

</details>

## Theory

### No network that passes messages sees more

Take a network in which each node gets a new vector from its own vector and the collection of those of its neighbors, and in which all nodes start alike. Claim: two nodes that have the same color after $k$ rounds have the same vector after $k$ layers.

At the start this is true. Suppose it holds after $k$ steps, and two nodes have the same color after $k + 1$. Then their signatures were the same: the same color before, and the same colors around, each equally often. So they had the same vector before and the same collection of vectors around them. The layer computes from these alone, so the new vectors are the same.

This holds for [every such network](dl-graph-message-passing), with any weights and any number of layers. If the colors cannot tell two graphs apart, no training will. The other direction needs a layer that never mixes up two collections, and [adding](dl-graph-gin) is a way to get one.

## Explanation

In a ring, every node has two neighbors that look like itself. One ring of six and two rings of three are full of such nodes, so no round ever finds a difference. The two molecules are real, with ten carbon atoms each. The colors do find the two atoms with three neighbors, and how far away from them the others are. What they miss is the length of the rings, because no node can notice that a path has led back to itself.

There are ways out. Nodes can get features that say more, such as the number of triangles around them or [positions from the Laplacian](dl-graph-laplacian-pe). Other methods color pairs of nodes instead of single ones, which sees more and costs more.

For most graphs none of this is needed. A random graph has so many different surroundings that after a few rounds nearly every node has a color of its own.

## Afterwards

<details>
<summary>Why can the method not tell a ring of six from two rings of three?</summary>

Every node has two neighbors with the same color as itself, in both graphs and in every round. So all nodes keep one color, and six nodes have it in both.

</details>

<details>
<summary>What does this say about networks for graphs?</summary>

Networks that only pass messages between neighbors are at most as good. Two nodes with the same color get the same vector, whatever the weights are.

</details>

<details>
<summary>Why must both graphs be colored together?</summary>

The number of a color is only its place in a sorted list of signatures. Two graphs have different lists, so the same number can mean different things.

</details>
