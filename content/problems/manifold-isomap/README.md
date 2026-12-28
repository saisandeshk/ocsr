---
name: manifold-isomap
title: Unroll a spiral, and one short cut that ruins it (Isomap)
tags: [dimensionality-reduction, graphs]
difficulty: Advanced
---

## Statement

A strip of paper is rolled up. An ant at one end is close to the next layer as the crow flies, and far away on foot. The ordinary distance measures through the air. If the points of your data lie on something that is rolled up or bent, the way *along* it is what counts. *Isomap* measures it: from neighbor to neighbor.

1. Each point is connected with its $k$ nearest points by an edge as long as their distance. An edge goes in both directions, so it exists if one of the two is among the nearest of the other.
2. The way between two points is the shortest one along the edges.
3. A [map is drawn](manifold-classical-mds) from the table of these ways.

- `neighbor_graph(X, k)` returns the table of the edges, $(N, N)$: the distance where there is an edge, 0 on the diagonal, and `np.inf` elsewhere. `X` is $(N, D)$.
- `shortest_ways(G)` returns the length of the shortest way between each two points, $(N, N)$, and `np.inf` where there is none.
- `isomap(X, k, dims)` returns the map, $(N, \text{dims})$. If the graph falls into pieces, raise a `ValueError`.

The starter brings `classical_mds(D, k)` along, which returns the pair `(places, values)`.

### Example

A spiral of 120 points. It is 113 long, and its ends are only 16 apart through the air. How long does the graph think it is, and how well does the map agree with the true position along the spiral?

```python
t = np.linspace(1.5 * np.pi, 5 * np.pi, 120)
X = np.column_stack([t * np.cos(t), t * np.sin(t)])
steps = np.linalg.norm(np.diff(X, axis=0), axis=1)
along = np.append(0, np.cumsum(steps))
print("true length", along[-1].round(1))
for k in (2, 4, 5, 10, 119):
    length = shortest_ways(neighbor_graph(X, k))[0, -1]
    agrees = np.corrcoef(isomap(X, k, 1)[:, 0], along)[0, 1]
    print(k, length.round(1), abs(agrees).round(2))
```

```text output
true length 112.8
2 112.8 1.0
4 112.7 1.0
5 39.8 0.83
10 38.3 0.41
119 16.4 0.36
```

With five neighbors instead of four, a single edge jumps from one layer to the next. It is enough to ruin everything.

### Rules

- A point is not its own neighbor. Among points at the same distance, those with the smaller number come first. $1 \le k < N$, and no two points are the same.
- `shortest_ways` has to manage 300 points in about a second.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: both directions</summary>

Enter the edges row by row first. Then `np.minimum(G, G.T)` puts in the ones that only the other point has.

</details>

<details>
<summary>Hint 2: by way of m</summary>

If one may also travel by way of point $m$, the way from $i$ to $j$ is the shorter one of $G_{ij}$ and $G_{im} + G_{mj}$. Allow one more point after the other. For a fixed $m$, this can be done for all pairs at once.

</details>

## Theory

### Why one loop over the middle points is enough

After point $m$ has been allowed, $G_{ij}$ is the shortest way that uses only the points $0$ to $m$ on the way. A shortest way through $m$ passes it once. Its two halves use only points before $m$, and their lengths are already in the table. So a single pass is right, whatever the order of the points. This is the method of Floyd and Warshall. It takes $N^3$ steps, and NumPy does $N^2$ of them at a time.

### Why the graph measures the length

On a small piece, a bent strip is nearly flat, so the distance through the air to a near neighbor is right. A long way is a sum of such short ones. The more points there are, the shorter the steps, and the closer the sum comes to the true length.

## Explanation

The choice of $k$ is a narrow path. If it is too small, the graph falls into pieces, and there is no way from one to the other. If it is too large, an edge jumps to the next layer. Such a short cut does not only change one distance: *all* ways between the inner and the outer part use it from then on. In the example the length falls from 113 to about 40.

One notices short cuts by the eigenvalues of the last step, or by trying several $k$: as long as the result is right, it hardly depends on $k$. With $k = N - 1$ every point is a neighbor of every other one, and Isomap is the ordinary map of straight distances.

The weakness lies in the nature of the method. It trusts single edges, and noise makes wrong ones. [LLE](lle-weights-and-embedding) looks only at neighborhoods and never at long ways. t-SNE and UMAP give up long distances altogether. For looking at data, they are used far more today. Isomap is worth a try if you believe that the data lie on *one* bent sheet and want to know the position on it.

`Isomap` in scikit-learn does the same with sparse graphs and Dijkstra's method from each point, which is faster for many points with few neighbors.

## Afterwards

<details>
<summary>What does Isomap measure instead of the straight distance?</summary>

The shortest way from neighbor to neighbor, which approximates the way along the surface on which the points lie.

</details>

<details>
<summary>What happens with one neighbor too many?</summary>

An edge can jump from one layer to another. All long ways then use this short cut, and the map collapses.

</details>

<details>
<summary>What happens with too few neighbors?</summary>

The graph falls into pieces, and there is no way between some points.

</details>
