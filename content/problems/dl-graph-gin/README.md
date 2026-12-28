---
name: dl-graph-gin
title: Adding tells more than averaging (GIN)
tags: [graphs, graph-neural-networks]
difficulty: Intermediate
---

## Statement

A layer for graphs gathers what the neighbors of a node say, and there are three usual ways: the sum, the mean and the maximum. They look interchangeable, but they are not. With two of them, a node cannot tell apart neighborhoods that are different. The graph isomorphism network (GIN) is built on the third.

`A`, $(N, N)$, holds 1 where there is an edge and 0 elsewhere, `X` is $(N, D)$. Write two functions:

- `gather(X, A, how)` returns for each node the `"sum"`, the `"mean"` or the `"max"` of the rows of its neighbors, $(N, D)$. The node itself does not count.
- `gin_layer(X, A, W1, W2, eps)` returns one layer of GIN, $(N, D_\text{out})$. $\mathcal{N}(i)$ are the neighbors of node $i$, `W1` is $(D, H)$, `W2` is $(H, D_\text{out})$, and `eps` is a number:

$$\text{out}_i = \text{ReLU}\!\Big(\big((1 + \varepsilon)\, x_i + \sum_{j \in \mathcal{N}(i)} x_j\big)\, W_1\Big)\, W_2$$

### Example

Nodes 0, 1 and 2 are not connected with each other. Node 0 has a red and a blue neighbor. Node 1 has two red and two blue ones. Node 2 has one red and two blue ones. Red is $(1, 0)$, blue is $(0, 1)$.

```python
red, blue = [1, 0], [0, 1]
colors = [red, blue, red, red, blue, blue, red, blue, blue]
centers = [0, 0, 1, 1, 1, 1, 2, 2, 2]
X = np.array([[0, 0]] * 3 + colors, dtype=float)
A = np.zeros((12, 12))
for i, center in enumerate(centers):
    A[center, 3 + i] = A[3 + i, center] = 1
for how in ("sum", "mean", "max"):
    print(how, gather(X, A, how)[:3].round(2).tolist())
```

```text output
sum [[1.0, 1.0], [2.0, 2.0], [1.0, 2.0]]
mean [[0.5, 0.5], [0.5, 0.5], [0.33, 0.67]]
max [[1.0, 1.0], [1.0, 1.0], [1.0, 1.0]]
```

The sum gives three different answers. For the mean, nodes 0 and 1 are the same, and for the maximum all three are.

### Rules

- `A` has zeros on its diagonal.
- A node without neighbors gathers zeros, whatever `how` is.
- `gin_layer` always takes the sum.

### Hints

<details>
<summary>Hint 1: the sum is a product</summary>

Row $i$ of `A @ X` adds up the rows of `X` at the ones in row $i$ of `A`.

</details>

<details>
<summary>Hint 2: the maximum over neighbors only</summary>

Make a table $(N, N, D)$ with `X[j]` where $j$ is a neighbor of $i$, and $-\infty$ where it is not, for example with `np.where(A[:, :, None] > 0, X, -np.inf)`. Then take the maximum over $j$, and repair the nodes without neighbors.

</details>

## Theory

### Why the sum can tell everything

What a node sees is a bag of features: which ones, and how often each of them. Let there be finitely many different features, and write number $c$ of them as a 1 in column $c$, as with red and blue. Then the sum *is* the list of how often each appears. Different bags give different sums, and nothing is lost.

The mean divides this list by its total. So it keeps the shares, and loses how many neighbors there are. The maximum keeps which features appear at all, and loses how often.

In general, features are not of this simple form, and different bags can have the same sum: $1 + 1 + 1$ and $1 + 2$, for example. If a network first turns each feature $x$ into a suitable $f(x)$, the sums differ again. In a GIN, the two matrices with the ReLU between them at the end of one layer do this for the sum in the next. This is also why it takes two matrices. With a single one, a whole family of bags would stay together.

## Explanation

$\varepsilon$ is there for the node itself. Look at a red node with one blue neighbor, and at a blue node with one red neighbor. With $\varepsilon = 0$ both add up to $(1, 1)$, and the layer gives them the same result. With $\varepsilon = 0.5$ they are $(1.5, 1)$ and $(1, 1.5)$. It can be learned or fixed. In the experiments of the paper, $\varepsilon = 0$ was as good.

More cannot be had from this kind of layer. Any network that only passes messages between neighbors is at most as good at telling graphs apart as [a simple procedure with colors](dl-graph-weisfeiler-lehman) from 1968, and a GIN reaches this limit.

This does not make the sum the best choice everywhere. If the number of neighbors is a matter of chance, as in a [sample of them](dl-graph-graphsage), the mean is the calmer one. The sum matters where counting matters, as with the atoms in a molecule.

## Afterwards

<details>
<summary>Which two neighborhoods does the mean confuse, and the sum does not?</summary>

One red and one blue neighbor, against two red and two blue ones. The shares are the same, the numbers are not.

</details>

<details>
<summary>What is the job of epsilon?</summary>

It makes the node itself count differently from its neighbors. Without it, a red node with a blue neighbor and a blue node with a red neighbor would be the same.

</details>

<details>
<summary>Why does each layer have two matrices with a ReLU between them?</summary>

Sums of plain features can agree for different neighborhoods. A small network can turn the features into others for which the sums differ. One matrix alone cannot, since a matrix of a sum is only the sum of the matrix products.

</details>
