---
name: dl-graph-link-prediction
title: Which edge is missing, and how to check it honestly (link prediction)
tags: [graphs, evaluation, recommendation]
difficulty: Intermediate
---

## Statement

"People you may know" is a question about a graph: between which two nodes is an edge missing? To find out how good a method is, one hides some edges, computes the scores without them, and checks whether the hidden pairs get higher scores than pairs that have no edge at all. The dangerous word is *without*. Every quantity must come from the graph in which the edges are hidden.

`A`, $(N, N)$, is the symmetric matrix of a graph with 1 for an edge, 0 for none, and 0 on the diagonal. Write three functions:

- `hide_edges(A, count, rng)` picks `count` different edges at random with `rng`. It returns a new matrix without them, $(N, N)$, and the hidden pairs, $(\text{count}, 2)$, with the smaller number first in each row.
- `adamic_adar(A)` returns the scores of all pairs, $(N, N)$, with zeros on the diagonal. Each common neighbor $w$ counts, and those with few neighbors $d_w$ count more:

$$s_{uv} = \sum_{w \,\in\, \mathcal{N}(u) \cap \mathcal{N}(v)} \frac{1}{\ln d_w}$$

- `check(scores, A, hidden)` returns the AUC: the probability that a random hidden pair has a higher score than a random pair without an edge in `A`, the full graph. Edges that were not hidden are in neither group.

`auc_rank(scores, labels)` computes the AUC from a list of pairs. `low_rank(A, k)` is another method to get scores, and `karate_club()` returns a graph.

### Example

Eight of the 78 edges of the karate club are hidden, a hundred times. Each method gets its scores once from the graph without them, and once, by mistake, from the full graph.

```python
A, right, wrong = karate_club(), [], []
for seed in range(100):
    rest, hidden = hide_edges(A, 8, np.random.default_rng(seed))
    methods = (adamic_adar, lambda B: low_rank(B, 6))
    right.append([check(method(rest), A, hidden) for method in methods])
    wrong.append([check(method(A), A, hidden) for method in methods])
print("common friends, low rank")
print("from the rest: ", np.mean(right, axis=0).round(2))
print("from all edges:", np.mean(wrong, axis=0).round(2))
```

```text output
common friends, low rank
from the rest:  [0.73 0.75]
from all edges: [0.74 0.99]
```

By mistake, the second method looks nearly perfect. It has seen the answers.

### Rules

- `A` is not changed. The new matrix is symmetric.
- All edges are equally likely to be hidden, and an edge appears once in the pairs, not once for each direction.
- A node with a single neighbor is never a common neighbor of two different nodes. No `inf` and no `nan` may appear because of it.
- Equal scores count one half in the AUC. `auc_rank` does this.

### Hints

<details>
<summary>Hint 1: each edge once</summary>

`np.argwhere(np.triu(A))` lists the pairs $(i, j)$ with $i < j$ that have an edge.

</details>

<details>
<summary>Hint 2: common neighbors as a product</summary>

The entry $(u, v)$ of $A A$ is $\sum_w A_{uw} A_{wv}$, the number of common neighbors. Put a weight for each $w$ between the two factors.

</details>

<details>
<summary>Hint 3: the pairs for the AUC</summary>

Collect the scores of the hidden pairs with label 1 and those of all pairs $i < j$ with $A_{ij} = 0$ with label 0.

</details>

## Explanation

Two people with a common friend are likely to know each other. The weight $1 / \ln d_w$ says which friend counts: somebody with two friends has introduced them to each other, while somebody with a thousand friends says little about any two of them. The formula was found by hand in 2003 for links between home pages, and it is still hard to beat in many networks of friends.

`low_rank` keeps the six strongest eigenvectors of the matrix and rebuilds it from them. This is the idea behind many methods that learn vectors for nodes. If the hidden edges are still in the matrix, the vectors are fitted to them, and the AUC rises from about three quarters to nearly 1. The common friends hardly gain, because their formula never looks at the pair itself. So how much a leak helps depends on the method, and the most flexible one gains the most. A comparison with a leak will choose it for the wrong reason.

In a graph network, a leak can go unnoticed. If the hidden edges are used to pass messages, the two ends have already exchanged their features, and the network only has to learn to see that.

A last warning: the AUC looks at all pairs without an edge as equals. In a real network there are millions of them for each missing edge. Even with an AUC of 0.95, the first hundred suggestions can all be wrong. That is why one also counts how many hidden edges are among the first ten or fifty.

## Afterwards

<details>
<summary>Which graph may be used to compute the scores, and which to choose the false pairs?</summary>

The scores come from the graph without the hidden edges. The false pairs come from the full graph, or a hidden edge could be counted as false.

</details>

<details>
<summary>Why does a common friend with few friends count more?</summary>

Someone who knows everybody is a common friend of nearly every pair, so it says little. Two of the few friends of a person are much more likely to have met.

</details>

<details>
<summary>Why does a method that learns vectors gain more from a leak than one that counts common friends?</summary>

The vectors are fitted to the edges in the matrix, so an edge that is still there has formed them. The count of common friends of two nodes does not depend on whether they have an edge.

</details>
