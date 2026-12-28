---
name: unsupervised-tsne-umap
title: What a t-SNE picture does not tell (perplexity and gradient)
tags: [dimensionality-reduction, visualization, optimization]
difficulty: Advanced
---

## Statement

A thousand columns, and one wants to *see* the data. *t-SNE* draws a map: points that are neighbors in the data are neighbors on the paper. Such pictures are everywhere, and people read things from them that are not there. You will build the two parts that matter, draw a map, and measure what became of the data.

**Neighbors in the data.** Each point $i$ gives every other one a probability, which falls with the distance:

$$p_{j \mid i} \propto e^{-\beta_i \lVert x_i - x_j \rVert^2}, \qquad p_{i \mid i} = 0$$

Each point has a $\beta_i$ of its own, such that it has the same number of neighbors as all others. This number is called the *perplexity*: $2^{H_i}$, where $H_i = -\sum_j p_{j \mid i} \log_2 p_{j \mid i}$. In a crowd, $\beta_i$ is large, and in the desert it is small.

**Forces on the paper.** For the places $y$, $(N, 2)$, let $w_{ij} = \frac{1}{1 + \lVert y_i - y_j \rVert^2}$ with $w_{ii} = 0$, and $q_{ij} = w_{ij} / \sum_{k,l} w_{kl}$. The gradient of the loss for the place of point $i$ is

$$g_i = 4 \sum_j (p_{ij} - q_{ij})\, w_{ij}\, (y_i - y_j)$$

- `affinities(X, perplexity)` returns the table of the $p_{j \mid i}$, $(N, N)$, with $i$ in the rows. `X` is $(N, D)$.
- `gradient(P, Y)` returns all $g_i$, $(N, 2)$. `P` is $(N, N)$ and `Y` is $(N, 2)$.

`draw(X, perplexity)` in the starter makes the map from both. `widths_and_gaps` measures how wide each group is, and how far the centers are apart.

### Example

Three groups in a row, in ten dimensions. The middle one is ten times as wide as the others, and the outer two are twice as far from each other as from the middle.

```python
rng = np.random.default_rng(0)
group = np.repeat([0, 1, 2], 30)
X = rng.normal(size=(90, 10)) * np.array([1, 10, 1])[group][:, None]
X[:, 0] += 60 * group
p = affinities(X, perplexity=10)[0]
print(p.sum().round(3), (2 ** -(p * np.log2(p + 1e-300)).sum()).round(3))
print("data", *widths_and_gaps(X, group))
print("map ", *widths_and_gaps(draw(X, perplexity=10), group))
```

```text output
1.0 10.0
data [3.0, 31.0, 3.0] [59.0, 61.0, 120.0]
map  [3.0, 3.0, 3.0] [18.0, 18.0, 18.0]
```

On the map, all three groups are equally wide, and all distances between them are the same.

### Rules

- Each perplexity has to be right to 0.01 %. It lies between 1 and $N - 1$, both excluded.
- The units of `X` are arbitrary. The same data in millimeters and in kilometers have to give the same table.
- No point occurs twice. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: search by halving</summary>

The perplexity falls when $\beta$ grows. So keep a lower and an upper bound for $\beta$, try the middle, and drop one half. Since $\beta$ can be $10^{-8}$ or $10^{8}$, halve the range of its *logarithm*. For the units: divide the squared distances of a row by their mean before you search.

</details>

<details>
<summary>Hint 2: no zeros in the sum</summary>

Subtract the smallest distance of the row before you take `np.exp`. That changes all weights by the same factor, and the largest one is 1.

</details>

<details>
<summary>Hint 3: a sum of arrows</summary>

`Y[:, None] - Y` has the shape $(N, N, 2)$, with the arrow from $j$ to $i$. Multiply it with one number for each pair, and add up over $j$.

</details>

## Theory

### Where the width goes

The number of neighbors is fixed, so a point in the wide group looks ten times as far as one in a narrow group. After that, both groups have the same table of probabilities. The width was divided out before the drawing began, and no drawing can bring it back.

### Where the distances go

Between groups, all $p$ are practically 0. How far apart two groups are does not appear in the table, only *that* they are apart. On the paper they push each other away until the force is negligible, and where they come to rest is decided by the start and by chance.

### Why the paper has another curve

In ten dimensions, a point can have 30 neighbors at the same distance. In a plane, there is no room for that. If one used the bell curve for the paper as well, everything would be pressed into one lump. The curve $\frac{1}{1 + d^2}$ falls much more slowly. So a moderate distance in the data may become a large one on the paper, and the groups come apart.

## Explanation

What one may read from such a map: points that lie together are probably neighbors in the data. What one may *not* read: how wide a group is, how far apart two groups are, and how dense they are. And with a small perplexity, even pure noise falls into little clumps that look like groups. So draw the map with several values, and trust only what stays.

The gradient is a balance. Where $p_{ij} > q_{ij}$, two points attract each other, and otherwise they repel. The programs in use compute the repulsion with the help of a tree or a grid, since $N^2$ pairs are too many from ten thousand points on. `draw` also takes `P` four times as large in the first steps, which makes the groups gather early.

*UMAP* is a relative with another curve and random samples of the pairs. It is faster and keeps the coarse arrangement somewhat better when it starts from a good place. The same warnings hold.

For anything but looking, use the original columns or [PCA](unsupervised-pca-projection): a clustering on the map finds the groups that the map has made.

## Afterwards

<details>
<summary>What may you conclude on a t-SNE map from the size of two groups and their distance?</summary>

Nothing. Each point is given the same number of neighbors, so all groups become about equally wide, and the distances between groups are not in the loss.

</details>

<details>
<summary>What does the perplexity say?</summary>

How many neighbors each point is meant to have. In a crowd it looks at a small region for that, and in the desert at a large one.

</details>

<details>
<summary>Why does t-SNE use a curve with a long tail on the paper?</summary>

A plane has less room than many dimensions. With the long tail, moderate distances may become large, and the points are not pressed into a lump.

</details>
