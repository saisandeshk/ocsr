---
name: graph-count-trees
title: A determinant that counts trees (Kirchhoff's theorem)
tags: [graphs, linear algebra, combinatorics]
difficulty: Advanced
---

## Statement

Ten villages are to be connected by nine roads, so that one can get from each to each. There are exactly 100,000,000 ways to choose the roads. Nobody counts them one by one: a table with ten rows is enough, and a determinant. The same table tells what an ohmmeter shows between two points of a net of wires.

A graph has the nodes $0, \dots, n - 1$ and a list of edges, pairs of nodes. A *spanning tree* is a choice of $n - 1$ edges that connects all nodes. The *Laplacian* of the graph is the matrix $L$ with the number of edges at node $i$ in the place $L_{ii}$, and minus the number of edges between $i$ and $j$ in the place $L_{ij}$. Cross out the row and the column of one node, and the determinant of the rest is the number of spanning trees. Write two functions.

- `trees(n, edges)` returns the number of spanning trees as an `int`.
- `resistance(n, edges, a, b)` returns the electrical resistance between the nodes `a` and `b` as a `Fraction`, if each edge is a wire with the resistance 1. It is $\frac{T'}{T}$, where $T$ is the number of spanning trees of the graph, and $T'$ that of the graph in which `a` and `b` are glued together to one node.

### Example

A square with one diagonal, ten nodes that are all connected, and the wires along the edges of a cube, measured along an edge and from corner to opposite corner.

```python
from itertools import combinations
print(trees(4, [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2)]))
print(trees(10, list(combinations(range(10), 2))))
cube = [(i, i ^ bit) for i in range(8) for bit in (1, 2, 4) if i < i ^ bit]
print(trees(8, cube), resistance(8, cube, 0, 1), resistance(8, cube, 0, 7))
```

```text output
8
100000000
384 7/12 5/6
```

### Rules

- An edge has two different ends. Two nodes can be connected by several edges, and these count as different: two nodes with three edges between them have 3 spanning trees.
- $n$ is between 1 and 40. A single node without edges has one spanning tree, the one without edges. A graph that is not in one piece has none.
- All results are exact. The numbers can have more than 50 digits, so a determinant in floats is not enough.
- In `resistance`, the graph is in one piece, and `a` and `b` are different. When they are glued together, the edges between them disappear, and all others stay.
- One call takes less than a second.

### Hints

<details>
<summary>Hint 1: an exact determinant</summary>

Elimination as usual, with `Fraction` in place of `float`. The determinant is the product of the pivots, and each exchange of two rows changes its sign.

</details>

<details>
<summary>Hint 2: glue two nodes together</summary>

What does the Laplacian of the glued graph look like, if one crosses out the row and the column of the glued node? Compare it with the Laplacian of the old graph.

</details>

## Theory

### Why a determinant counts

Call the crossed-out node the root $r$, and let $D(G)$ be the determinant that remains. Let $T(G)$ be the number of spanning trees. Both follow the same rule, and that is the proof.

*The trees.* Take an edge $e$ from $r$ to a node $v$. The spanning trees without $e$ are those of $G - e$, the graph without this edge. The trees with $e$ belong to the spanning trees of $G / e$, the graph in which $v$ is glued to $r$. So $T(G) = T(G - e) + T(G / e)$.

*The determinant.* The edge $e$ appears in the remaining matrix at a single place: as a 1 in the sum $L_{vv}$. A determinant is linear in each row, so

$$D(G) = D(G - e) + (\text{the determinant without row and column } v)$$

But crossing out $v$ as well gives exactly the matrix of $G / e$. So $D(G) = D(G - e) + D(G / e)$.

Each step makes the graph smaller, until $r$ has no edge left. If $r$ is alone, both numbers are 1, with the determinant of a matrix without rows equal to 1. If there are other nodes, there is no spanning tree, and the determinant is 0 as well, because then every row of the remaining matrix adds up to 0. So $D = T$ for all graphs.

### Why the same table knows the resistance

Send a current of 1 into $b$ and take it out at $a$. If $u_i$ is the voltage of node $i$ and $u_a = 0$, then the current through a wire is the difference of its two voltages. At each node, the sum of the outgoing currents is $\sum_j (u_i - u_j)$, and that is row $i$ of $L u$. So $L u$ is 1 at $b$ and 0 at all others except $a$. With row and column $a$ crossed out, Cramer's rule gives $u_b$ as a quotient of two determinants. Above stands the one in which $b$ is crossed out too, which is $T'$. Below stands $T$.

## Explanation

For $n$ nodes that are all connected, the number is $n^{n-2}$, a formula named after Arthur Cayley. For $n = 10$ that is $10^8$. A program could still go through all of them one by one. For 40 nodes there are $40^{38}$ trees, and only the determinant is left.

On a cube of wires, the resistance is $\frac{7}{12}$ along an edge and $\frac{5}{6}$ from corner to opposite corner. The second is a well-known question for students of physics, which one can answer with symmetry. The program needs no symmetry.

For a wire between $a$ and $b$, the resistance has one more meaning: it is the fraction of the spanning trees that contain this wire. In the cube each tree has 7 of the 12 edges, and all edges are alike, so each edge is in $\frac{7}{12}$ of the trees.

Gustav Kirchhoff published this in 1847, in a work about electrical currents.

## Afterwards

<details>
<summary>How do you count the spanning trees of a graph?</summary>

Take the Laplacian, cross out one row and the column of the same node, and compute the determinant.

</details>

<details>
<summary>What stands in the Laplacian of a graph?</summary>

On the diagonal the number of edges at each node, and elsewhere minus the number of edges between the two nodes. Every row adds up to 0.

</details>

<details>
<summary>What does the determinant say about a graph that is not in one piece?</summary>

It is 0, since there is no spanning tree.

</details>
