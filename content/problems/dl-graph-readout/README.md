---
name: dl-graph-readout
title: Many graphs in one batch, one row for each (readout)
tags: [graphs, graph-neural-networks, pooling]
difficulty: Beginner
---

## Statement

Is this molecule poisonous? The question is about a whole graph, while the layers of a network give features for each atom. And molecules have different sizes, so they do not fit into one array as pictures do. Both problems have a neat solution. All graphs of a batch become one large graph whose parts are not connected, and at the end the rows of each part are pooled into one.

Write two functions:

- `collate(graphs)` takes a list of pairs `(x, edges)`. `x`, $(n, D)$, has the features of the nodes of one graph, and `edges`, $(e, 2)$, has pairs of node numbers that start at 0 in each graph. Return three arrays for the large graph:
  - the features of all nodes, $(N, D)$, with $N$ as the sum of all $n$,
  - all edges, $(E, 2)$, with the numbers that the nodes have now,
  - the owner of each node, $(N,)$: the number of its graph in the list.
- `readout(h, owner, G, how)` pools the features `h`, $(N, D)$, of each of the `G` graphs with `"sum"`, `"mean"` or `"max"`. The result is $(G, D)$.

### Example

Three molecules, with carbon as $(1, 0, 0)$, hydrogen as $(0, 1, 0)$ and oxygen as $(0, 0, 1)$: water, ethene, and cyclopropane.

```python
C, H, O = np.eye(3)
water = np.array([O, H, H]), np.array([[0, 1], [0, 2]])
double = [[0, 1], [0, 2], [0, 3], [1, 4], [1, 5]]
ethene = np.array([C, C, H, H, H, H]), np.array(double)
ring = [[0, 1], [1, 2], [2, 0], [0, 3], [0, 4], [1, 5], [1, 6], [2, 7], [2, 8]]
cyclopropane = np.array([C] * 3 + [H] * 6), np.array(ring)
x, edges, owner = collate([water, ethene, cyclopropane])
print(owner)
print(edges[2:4].tolist())
for how in ("sum", "mean", "max"):
    print(how, readout(x, owner, 3, how).round(2).tolist())
```

```text output
[0 0 0 1 1 1 1 1 1 2 2 2 2 2 2 2 2 2]
[[3, 4], [3, 5]]
sum [[0.0, 2.0, 1.0], [2.0, 4.0, 0.0], [3.0, 6.0, 0.0]]
mean [[0.0, 0.67, 0.33], [0.33, 0.67, 0.0], [0.33, 0.67, 0.0]]
max [[0.0, 1.0, 1.0], [1.0, 1.0, 0.0], [1.0, 1.0, 0.0]]
```

The sum gives the formulas H₂O, C₂H₄ and C₃H₆. For the mean, the last two are the same. The maximum says which elements occur.

### Rules

- The nodes keep their order, and so do the edges: first all of the first graph, then all of the second.
- A graph can have no edges, and even no nodes. Its row in the readout is 0, whatever `how` is.
- `edges` and `owner` hold whole numbers.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: new numbers for the nodes</summary>

The nodes of a graph come after those of all earlier graphs. So its node numbers grow by the number of nodes seen so far.

</details>

<details>
<summary>Hint 2: rows that belong together</summary>

`np.add.at(out, owner, h)` adds row $i$ of `h` to row `owner[i]` of `out`. `np.maximum.at` does the same with the maximum.

</details>

<details>
<summary>Hint 3: graphs without nodes</summary>

`owner` never names them. If the last graph is empty, only `G` tells you that it exists.

</details>

## Explanation

In the large graph no edge leads from one part to another. A layer that [passes messages along edges](dl-graph-message-passing) therefore gives each node exactly what it would get in its own graph. So nothing in the network has to know about batches, and only the readout looks at `owner`. There is no padding either, unlike in a batch of sentences.

As matrices, this is one large matrix with the matrices of the graphs as blocks along the diagonal, and zeros elsewhere.

The way of pooling decides what the network can know about the whole. For the sum, the size of the graph counts, which fits quantities that grow with it, such as the mass of a molecule. The mean fits shares and properties that do not depend on the size. The maximum answers whether something occurs somewhere. For telling graphs apart, [the sum keeps the most](dl-graph-gin). But a network that has seen only small graphs meets much larger sums when a large one comes.

All three have one property that is needed here: the order of the nodes does not matter. Numbering the atoms differently does not make another molecule.

## Afterwards

<details>
<summary>Why can graphs of different sizes share a batch without padding?</summary>

They become one graph with separate parts. The layers work on nodes and edges, and do not care how many of each there are. An array with the owner of each node keeps the parts apart at the end.

</details>

<details>
<summary>Which readout should predict the mass of a molecule?</summary>

The sum, because the mass is a sum over the atoms. The mean would give two molecules with the same shares of elements the same result.

</details>

<details>
<summary>Why not take the features of the first node as those of the graph?</summary>

Nodes have no order. With other numbers for the same nodes, the result would change although the graph is the same.

</details>
