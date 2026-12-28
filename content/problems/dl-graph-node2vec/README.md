---
name: dl-graph-node2vec
title: A walk that stays close or goes far (node2vec)
tags: [graphs, random-walks, embeddings, probability]
difficulty: Intermediate
---

## Statement

A random walk through a graph can be used to describe a node by [what is around it](dl-graph-deepwalk). But what does "around" mean: the few nodes next to it, or the wider region? A plain walk leaves this to chance. The walker of node2vec has two controls for it, because it remembers one thing: where it was before.

`A`, $(N, N)$, holds the weights of the edges, 0 where there is none. The walker came from $t$ and is now at $v$. The probability to go on to $x$ is proportional to $\alpha \cdot A_{vx}$, with

$$\alpha = \begin{cases} 1/p & \text{if } x = t, \text{ so the walker goes back} \\ 1 & \text{if there is an edge between } t \text{ and } x \\ 1/q & \text{otherwise} \end{cases}$$

Write two functions:

- `step_probabilities(A, before, now, p, q)` returns the probabilities of all nodes to be next, $(N,)$. They add up to 1.
- `walk(A, start, length, p, q, rng)` returns the `length` nodes of one walk, $(\text{length},)$, the start included. The first step has no node before it, so its probabilities are proportional to $A_{vx}$ alone.

### Example

The walker went from node 0 to node 1. From there, it can go back to 0, to 2, which is also a neighbor of 0, or away to 3 and 4.

```python
A = np.zeros((5, 5))
for i, j in [(0, 1), (0, 2), (1, 2), (1, 3), (1, 4)]:
    A[i, j] = A[j, i] = 1
for p, q in [(1, 1), (1, 4), (1, 0.25), (0.1, 1)]:
    print(f"p = {p}, q = {q}:", step_probabilities(A, 0, 1, p, q).round(2))
```

```text output
p = 1, q = 1: [0.25 0.   0.25 0.25 0.25]
p = 1, q = 4: [0.4 0.  0.4 0.1 0.1]
p = 1, q = 0.25: [0.1 0.  0.1 0.4 0.4]
p = 0.1, q = 1: [0.77 0.   0.08 0.08 0.08]
```

A large $q$ keeps the walker near node 0, a small one sends it away, and a small $p$ sends it back.

### Rules

- `A` is symmetric with zeros on the diagonal, and every node has a neighbor.
- `p` and `q` are positive.
- There is an edge from `before` to `now`.
- The walk is a NumPy array of whole numbers, drawn with `rng`. `length` is at least 1.

### Hints

<details>
<summary>Hint 1: first the edges, then the factors</summary>

Start with the row `A[now]`. It is 0 for all nodes that cannot be reached, and stays so when it is multiplied by a factor.

</details>

<details>
<summary>Hint 2: three cases for all nodes at once</summary>

`np.where(A[before] > 0, 1, 1 / q)` gives the second and third case for all nodes. Then set the factor of the one node `before` to $1/p$.

</details>

## Theory

### Which way is "away"?

The next node $x$ is a neighbor of $v$, and $v$ is a neighbor of $t$. So $x$ is 0, 1 or 2 edges away from $t$, and never more. These are the three cases. The distance to $t$ is what the walker controls:

- With a large $q$, steps to distance 2 are rare. The walker stays around the start, and sees its neighborhood from all sides, like a search in breadth.
- With a small $q$, it prefers to move away from where it was, like a search in depth.
- With a large $p$, it seldom returns at once, and wastes fewer steps on nodes that it has seen.

With $p = q = 1$ all factors are 1, and it is the plain walk of DeepWalk.

## Explanation

The walk has a memory of one step. Where it goes depends on where it is and where it was. To make it fast, one can compute and store the probabilities for every pair $(t, v)$ joined by an edge. In a graph with large hubs, this table is huge, and many programs compute the row only when it is needed, as you do here.

What are the two controls good for? According to the paper, walks that stay close find nodes with the same *role*, such as hubs, or bridges between groups, because they see the pattern right around a node. Walks that go far find nodes in the same *community*. Later studies found this difference to be less clear than it sounds. In any case, $p$ and $q$ are chosen like all such numbers, by trying which vectors work best in the task at hand.

After the walks, nothing is new. They are read as sentences, and [the nodes get vectors like words](dl-graph-deepwalk).

## Afterwards

<details>
<summary>What are the three cases for the next node?</summary>

It is the node the walker came from, a neighbor of that node, or neither. In other words: 0, 1 or 2 edges away from the node before.

</details>

<details>
<summary>What does a small q do?</summary>

It makes steps away from the node before more likely. The walk leaves its surroundings and gets far.

</details>

<details>
<summary>Why is the current node not enough to know the probabilities?</summary>

The factors depend on the distance between the next node and the one before. So the pair of the last two nodes decides.

</details>
