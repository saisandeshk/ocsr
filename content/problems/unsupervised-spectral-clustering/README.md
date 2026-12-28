---
name: unsupervised-spectral-clustering
title: Cut where the fewest threads run (spectral clustering)
tags: [clustering, graphs, linear-algebra]
difficulty: Advanced
---

## Statement

Two rings, one inside the other. Their centers are the same, so [k-means](unsupervised-kmeans-assignment) is helpless. But along each ring, one can go from neighbor to neighbor, and between the rings there is a gap. Tie neighbors together with threads, strong ones for near points and weak ones for far points. Then the question is where to cut so that the fewest threads tear. *Spectral clustering* answers it with eigenvectors.

1. The threads: $W_{ij} = e^{-\lVert x_i - x_j \rVert^2 / (2 s^2)}$, and 0 on the diagonal.
2. With the sum $d_i$ of all threads of point $i$, the *normalized Laplacian* is

$$L = I - D^{-1/2}\, W\, D^{-1/2}, \qquad L_{ij} = \delta_{ij} - \frac{W_{ij}}{\sqrt{d_i d_j}}$$

3. Take the eigenvectors of the $k$ smallest eigenvalues of $L$ as columns, and bring each *row* to the length 1. These rows are new coordinates for the points.
4. In these coordinates, the groups are compact heaps, and k-means finds them.

Write three functions. The fourth, `k_means(Z, k)`, is there already.

- `threads(X, width)` returns $W$, $(N, N)$, for points `X`, $(N, D)$, and $s$ = `width`.
- `coordinates(W, k)` returns the pair `(Z, values)`: the new coordinates, $(N, k)$, and the $k$ smallest eigenvalues, $(k,)$, in ascending order.
- `spectral_clustering(X, k, width)` returns the labels that `k_means` gives to the new coordinates, $(N,)$.

### Example

A ring of 40 points inside a ring of 80. K-means cuts both in half. With threads that are too long, the new method does the same.

```python
rng = np.random.default_rng(0)
ring = np.repeat([0, 1], [40, 80])
angle = np.concatenate([np.arange(40) / 40, np.arange(80) / 80]) * 2 * np.pi
X = np.where(ring, 5, 2)[:, None] * np.column_stack([np.cos(angle), np.sin(angle)])
X += 0.1 * rng.normal(size=(120, 2))

def right(labels):
    same = np.mean(labels == ring)
    return max(same, 1 - same)

print("k-means", right(k_means(X, 2)))
for width in (0.3, 0.5, 1.0, 2.0):
    print(width, right(spectral_clustering(X, 2, width)))
print([f"{v:.0e}" for v in coordinates(threads(X, 0.5), 3)[1][1:]])
```

```text output
k-means 0.5
0.3 1.0
0.5 1.0
1.0 1.0
2.0 0.5
['2e-07', '7e-03']
```

### Rules

- Each point has at least one thread that is not 0.
- An eigenvector and its negative are equally good, and so are other bases for equal eigenvalues. The tests look at dot products of the rows of $Z$ and at the groups, and not at signs.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: no matrix for the diagonal</summary>

$D^{-1/2} W D^{-1/2}$ divides the entry $(i, j)$ by $\sqrt{d_i}$ and by $\sqrt{d_j}$. With `r = np.sqrt(d)`, what does `r[:, None] * r` contain?

</details>

<details>
<summary>Hint 2: which eigenvalues come first?</summary>

`np.linalg.eigh` is for symmetric matrices. It returns the eigenvalues in ascending order, and the vectors as *columns*.

</details>

## Theory

### Why eigenvalues of 0 count the pieces

For any vector $f$ with one number for each point,

$$f^\top L f = \frac{1}{2} \sum_{i,j} W_{ij} \left( \frac{f_i}{\sqrt{d_i}} - \frac{f_j}{\sqrt{d_j}} \right)^2$$

This is never negative, and it is 0 only if $f_i / \sqrt{d_i}$ is the same for all points that are tied together. If the graph falls into two pieces without any thread between them, there are two independent vectors like this, one for each piece. So the number of eigenvalues that are 0 is the number of separate pieces.

With weak threads between the pieces, these eigenvalues are no longer 0, but still small, and the vectors are still nearly constant within each piece.

### Why the rows are heaps

In the vectors for the two pieces, all points of one piece have the same entries up to $\sqrt{d_i}$. Bringing the rows to the length 1 removes this factor. Then all points of a piece have the *same* coordinates, however long and bent the piece is. The ring has become a point.

## Explanation

The step to new coordinates does the work, and k-means at the end only reads off the result. The first eigenvalue is always 0. The last line of the example shows the second and the third: the second is practically 0 as well, and the third is ten thousand times as large. This jump tells that there are two groups.

The width of the threads is the delicate choice. If it is too large, threads reach from ring to ring, and the cut goes through the middle again. If it is too small, each ring breaks into pieces, there are many eigenvalues near 0, and which pieces come together is an accident. A common remedy ties each point to its ten nearest neighbors only, whatever the distance is.

Why divide by the degrees at all? The cheapest cut without this condition is to snip off a single point at the edge, which has few threads. The normalization measures the torn threads against all threads of the group, so that tiny groups are expensive.

All eigenvectors of a matrix with $N^2$ entries are too much for more than some ten thousand points. `SpectralClustering` in scikit-learn computes only the few that are needed, from a sparse matrix. The same eigenvectors, used as a map, are called *Laplacian eigenmaps*.

## Afterwards

<details>
<summary>What do the eigenvalues near 0 of a graph's Laplacian tell you?</summary>

How many pieces the graph has that are not connected, or hardly.

</details>

<details>
<summary>What happens to a bent group in the coordinates made from the eigenvectors?</summary>

It shrinks to nearly a point, since the vectors are nearly constant along strong threads. After that, k-means finds it.

</details>

<details>
<summary>What goes wrong if the threads reach too far?</summary>

They connect the groups with each other, and the method behaves like k-means on the original points.

</details>
