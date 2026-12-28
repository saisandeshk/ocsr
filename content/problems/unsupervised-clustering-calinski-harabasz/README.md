---
name: unsupervised-clustering-calinski-harabasz
title: How many groups are there? Two judges, and a ring that fools both
tags: [clustering, evaluation]
difficulty: Intermediate
---

## Statement

K-means finds as many groups as you ask for. To choose the number, one needs a judge that looks at a clustering and says how good it is, without any truth to compare with. Two are used a lot. Both compare how compact the groups are with how far they are apart, and both need only the centers. Let $\mu$ be the mean of all $N$ points, and $\mu_k$ that of group $k$ with $n_k$ points.

The *Calinski-Harabasz index* compares squared distances. Larger is better:

$$\text{CH} = \frac{\sum_k n_k \lVert \mu_k - \mu \rVert^2 \,/\, (K - 1)}{\sum_n \lVert x_n - \mu_{k(n)} \rVert^2 \,/\, (N - K)}$$

The *Davies-Bouldin index* asks each group for its worst neighbor. Smaller is better. With $s_k$, the mean distance of the points of group $k$ to their center:

$$\text{DB} = \frac{1}{K} \sum_k \max_{j \ne k} \frac{s_k + s_j}{\lVert \mu_k - \mu_j \rVert}$$

- `calinski_harabasz(X, labels)` and `davies_bouldin(X, labels)` return these numbers as floats. `X` is $(N, D)$, and `labels` is $(N,)$ with whole numbers of any kind.

`k_means(X, k)` in the starter returns labels for `k` groups.

### Example

Four heaps: both judges choose 4. Then a ring with a heap in the middle, once divided correctly and once by k-means, which cuts straight through. Both judges prefer the wrong one.

```python
def judge(name, X, labels):
    ch, db = calinski_harabasz(X, labels), davies_bouldin(X, labels)
    print(name, round(ch), round(db, 2))

rng = np.random.default_rng(0)
heaps = np.array([[0, 0], [8, 0], [0, 8], [9, 9]])
X = heaps[np.arange(120) % 4] + rng.normal(size=(120, 2))
for k in (2, 3, 4, 5, 6):
    judge(k, X, k_means(X, k))

angle, right = rng.uniform(0, 2 * np.pi, 100), np.repeat([0, 1], [60, 100])
ring = 5 * np.column_stack([np.cos(angle), np.sin(angle)])
X = np.vstack([0.5 * rng.normal(size=(60, 2)), ring])
judge("right", X, right)
judge("k-means", X, k_means(X, 2))
```

```text output
2 80 0.72
3 171 0.59
4 686 0.32
5 596 0.56
6 550 0.81
right 1 8.08
k-means 79 1.05
```

### Rules

- There are at least 2 groups and fewer groups than points. Otherwise, both raise a `ValueError`.
- If all points lie exactly on their centers, CH is `inf`, without a warning. No two centers are the same in the tests of DB.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a center for each point</summary>

`np.unique(labels, return_inverse=True)[1]` numbers the groups from 0. With the centers in an array $(K, D)$ and these numbers as an index, you get the center of each point.

</details>

<details>
<summary>Hint 2: not the group itself</summary>

The table of the ratios has a 0 as the denominator on its diagonal. Set these distances to infinity before you divide. What does that make of the ratio, and can it still be the largest?

</details>

## Theory

### Where CH comes from

The total scatter of all points around their common mean is always the sum of two parts, the scatter *inside* the groups and that *between* them:

$$\sum_n \lVert x_n - \mu \rVert^2 = \sum_n \lVert x_n - \mu_{k(n)} \rVert^2 + \sum_k n_k \lVert \mu_k - \mu \rVert^2$$

More groups always make the first part smaller, until each point is alone. So the parts are divided by $N - K$ and $K - 1$, the numbers of free values in each. This is the same fraction with which statisticians test whether several groups have different means.

### Why the ring loses

Both judges replace a group by its center. The center of the ring lies in the middle of the ring, where the heap is. So the centers of the right groups are on top of each other, and for the judges, the groups are not apart at all.

## Explanation

The judges have the same idea of a group as k-means: a compact heap around a center. So they are good at choosing $k$ *for k-means*, and useless for deciding whether k-means was the right method. If one compares [DBSCAN](problem-96-dbscan-region-query) with k-means by such a number, k-means wins, whatever is true.

The two do not always agree. CH looks at sums, and large groups dominate it. DB looks at each group's worst neighbor, so a single pair that lies too close spoils it, and tells you where to look.

Neither can say "there are no groups". Both start at $k = 2$, and one of the values is always the best. A uniform cloud has its best $k$, too. To notice this, compute the same numbers for random points in the same region and compare.

Both cost only $N \cdot K$ distances. The [silhouette](unsupervised-silhouette-score) looks at all pairs of points, is more careful and much slower. It has the same weakness for rings.

## Afterwards

<details>
<summary>Which idea of a group is built into the Calinski-Harabasz and the Davies-Bouldin index?</summary>

A compact heap around its center, far from other centers. That is also the idea of k-means.

</details>

<details>
<summary>Why do both prefer a wrong division for a ring around a heap?</summary>

The center of the ring lies in the heap. By their centers, the two right groups are not apart.

</details>

<details>
<summary>What can such an index not tell you?</summary>

Whether there are any groups at all. Some number of groups is always the best one, even in uniform noise.

</details>
