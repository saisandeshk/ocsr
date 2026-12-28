---
name: manifold-classical-mds
title: A map from a table of distances (classical MDS)
tags: [dimensionality-reduction, linear-algebra, geometry]
difficulty: Intermediate
---

## Statement

At the back of an old road atlas is a table with the distance between each two towns. Can one draw the map from it, without knowing where a single town lies? One can, and not by trial and error. *Classical multidimensional scaling* turns distances into dot products, and dot products into coordinates.

If the points lie around 0, the dot product of two of them follows from the squared distances. Take the table of the $-\frac{1}{2} D_{ij}^2$, subtract from each entry the mean of its row and the mean of its column, and add the mean of the whole table:

$$B_{ij} = -\frac{1}{2} \Big( D_{ij}^2 - \overline{D_{i\cdot}^2} - \overline{D_{\cdot j}^2} + \overline{D_{\cdot\cdot}^2} \Big)$$

With the eigenvalues $\lambda_1 \ge \lambda_2 \ge \dots$ of $B$ and their eigenvectors $v_m$, the coordinate $m$ of point $i$ is $\sqrt{\lambda_m}\, v_{m,i}$.

Write `classical_mds(D, k)`. `D` is $(N, N)$, symmetric, with zeros on the diagonal. Return the pair `(places, values)`: the first $k$ coordinates of each point, $(N, k)$, and *all* eigenvalues, $(N,)$, from the largest to the smallest.

### Example

Four towns at the corners of a rectangle with the sides 3 and 4. Two eigenvalues are not 0, so the map needs two dimensions. Then a center with three towns around it, each one hour away, and two hours from each other. The negative eigenvalue says that no map can show this, in any number of dimensions.

```python
D = np.array([[0.0, 3, 5, 4], [3, 0, 4, 5], [5, 4, 0, 3], [4, 5, 3, 0]])
places, values = classical_mds(D, 2)
print(values.round(6) + 0.0)
print(np.linalg.norm(places[:, None] - places, axis=2).round(6))
star = np.array([[0.0, 1, 1, 1], [1, 0, 2, 2], [1, 2, 0, 2], [1, 2, 2, 0]])
print(classical_mds(star, 2)[1].round(6) + 0.0)
```

```text output
[16.  9.  0.  0.]
[[0. 3. 5. 4.]
 [3. 0. 4. 5.]
 [5. 4. 0. 3.]
 [4. 5. 3. 0.]]
[ 2.    2.    0.   -0.25]
```

### Rules

- A coordinate for a negative eigenvalue is 0 for all points.
- The map may be turned or mirrored. The tests look at distances and eigenvalues, and not at coordinates.
- $1 \le k \le N$. `D` is not changed.

### Hints

<details>
<summary>Hint 1: subtract the means</summary>

`mean(axis=0)` and `mean(axis=1, keepdims=True)` have shapes that NumPy subtracts from the table row by row and column by column. For a symmetric table they contain the same numbers.

</details>

<details>
<summary>Hint 2: the order</summary>

`np.linalg.eigh` returns the eigenvalues in ascending order and the vectors as columns. You need both in reverse.

</details>

## Theory

### From distances to dot products

For points around 0, $D_{ij}^2 = \lVert x_i \rVert^2 + \lVert x_j \rVert^2 - 2\, x_i \cdot x_j$. The first two terms are in the way. The mean of row $i$ is $\lVert x_i \rVert^2 + c$ with a constant $c$, since the $x_j$ add up to 0. So subtracting the means of row and column takes away exactly these two terms, and what is left is $-2\, x_i \cdot x_j$.

### From dot products to coordinates

$B = X X^\top$ has eigenvectors at right angles to each other. With $B = V \Lambda V^\top$, the rows of $V \Lambda^{1/2}$ have the same dot products as the points themselves. So they have the same lengths and the same distances. They are the points, up to a turn or a mirror image, which no table of distances can know.

Taking only the first $k$ columns keeps the directions in which the points are spread the most.

## Explanation

For ordinary distances, the result is the same as that of [PCA](unsupervised-pca-projection), though PCA has the points and this method has only the table. $X X^\top$ and $X^\top X$ have the same eigenvalues except for zeros.

The eigenvalues are worth more than the picture. They say how many dimensions the table needs. If one is clearly negative, the table is not one of straight distances. For the center and its three towns this can be seen directly: the center would have to lie in the middle between each two of them, and on a straight line there is only one point on the other side.

Travel times, dissimilarities given by people, and distances in graphs often have small negative eigenvalues. One leaves them out and gets the closest map in the sense of dot products. If one wants the *distances* to fit as well as possible instead, one has to search step by step. That is what `MDS` in scikit-learn does by default.

The trick with the means appears again when [kernels are centered](manifold-kernel-pca), and the whole method is the last step of [Isomap](manifold-isomap).

## Afterwards

<details>
<summary>How do you get from a table of distances to coordinates?</summary>

Square the distances, subtract the means of rows and columns, and multiply by minus one half. That gives dot products, whose eigenvectors, times the roots of the eigenvalues, are the coordinates.

</details>

<details>
<summary>What does a clearly negative eigenvalue say?</summary>

The table cannot be made of straight distances between points, in any number of dimensions.

</details>

<details>
<summary>What can the map not know?</summary>

How it is turned, and whether it is a mirror image. The distances are the same.

</details>
