---
name: dl-graph-message-passing
title: Every node asks its neighbors (message passing)
tags: [graphs, graph-neural-networks, numpy]
difficulty: Beginner
---

## Statement

A graph has nodes and edges: people and who knows whom, atoms and their bonds. No node comes first, and each has a different number of neighbors, so neither a table nor a convolution fits. Almost all networks for graphs are built from the same step instead. Each edge carries a message from one node to another, and each node gathers what arrives.

Write `message_passing(x, edges, message, gather)`:

- `x` is $(N, D)$, one row of features for each of $N$ nodes.
- `edges` is $(E, 2)$, whole numbers. A row $(s, r)$ is an edge from the sender $s$ to the receiver $r$.
- `message` is a function. It takes the features of all senders and of all receivers, both $(E, D)$, and returns the messages, $(E, M)$.
- `gather` is `"sum"`, `"mean"` or `"max"`.

The result is $(N, M)$. With $m_e$ as the message of edge $e$, row $i$ is

$$\text{out}_i = \underset{e\,:\,r_e = i}{\text{gather}}\; m_e$$

Do it without a loop over the edges.

### Example

Five people know each other in a chain, 0 – 1 – 2 – 3 – 4. At first, each has a piece of news that only they know, a 1 in their own column. In each round, everybody tells all they know to both neighbors.

```python
chain = np.array([[0, 1], [1, 2], [2, 3], [3, 4]])
edges = np.concatenate([chain, chain[:, ::-1]])
known = np.eye(5)
for _ in range(2):
    heard = message_passing(known, edges, lambda s, r: s, "max")
    known = np.maximum(known, heard)
    print(known.astype(int), "\n")
```

```text output
[[1 1 0 0 0]
 [1 1 1 0 0]
 [0 1 1 1 0]
 [0 0 1 1 1]
 [0 0 0 1 1]] 

[[1 1 1 0 0]
 [1 1 1 1 0]
 [1 1 1 1 1]
 [0 1 1 1 1]
 [0 0 1 1 1]]
```

After two rounds, person 0 knows the news of 1 and 2, but not that of 3. A network with $k$ such steps sees $k$ edges far.

### Rules

- An edge works in one direction only. If a message is to go both ways, both rows are in `edges`, as in the example.
- The same edge can be there twice, and then its message counts twice.
- A node that receives nothing gets zeros, whatever `gather` is.
- `message` is called once, with all edges.

### Hints

<details>
<summary>Hint 1: features for each edge</summary>

`x[edges[:, 0]]` is $(E, D)$: the features of the sender of each edge.

</details>

<details>
<summary>Hint 2: several messages for one node</summary>

`out[receivers] += m` keeps only one message for each node, because NumPy reads `out[receivers]` once, adds, and then writes. `np.add.at(out, receivers, m)` adds one after the other. For the maximum there is `np.maximum.at`.

</details>

<details>
<summary>Hint 3: nodes that receive nothing</summary>

`np.bincount(receivers, minlength=N)` counts the messages of each node. A maximum has to start from something smaller than every message, so the empty nodes need a repair at the end.

</details>

## Explanation

The three parts of the step can be chosen freely, and each choice has a name of its own. If the message is $W x_s$ and the mean is taken, it is close to a [graph convolution](dl-graph-gcn). If messages get weights that depend on sender and receiver, it is [attention on a graph](dl-graph-gat). If the message is computed from the difference $x_s - x_r$ of two positions, it works on clouds of points.

Two properties hold for all of them. The order in which the edges are listed changes nothing, since a sum, a mean and a maximum do not care about order. And if the nodes get other numbers, the rows of the result move along with them and keep their values. A network that takes the matrix of all connections as a flat list of numbers has neither property. It would have to learn the same graph anew for every numbering.

The gathering decides what can be known afterwards. A sum grows with the number of neighbors. A mean forgets how many there were, and a maximum forgets how often each message came. [What this costs](dl-graph-gin) is a page of its own.

## Afterwards

<details>
<summary>Why can the gathering not be a layer that puts all messages next to each other?</summary>

Nodes have different numbers of neighbors, so the input would have different lengths. And neighbors have no order, so any order that one picks would change the result.

</details>

<details>
<summary>How far does a node see after three steps?</summary>

Three edges. Each step moves information along one edge, so what is four edges away has not arrived yet.

</details>

<details>
<summary>What goes wrong with <code>out[receivers] += m</code>?</summary>

If a receiver appears several times, only its last message is added. The others are overwritten, without an error.

</details>
