---
name: unsupervised-k-medoids
title: A center that is one of the points (k-medoids)
tags: [clustering, outliers]
difficulty: Intermediate
---

## Statement

[K-means](unsupervised-kmeans-assignment) puts each center into the mean of its points. There are data without a mean: what is the average of "kitten" and "sitting"? And where there is one, a single point far outside drags it along. *K-medoids* takes a point of the group itself as its center: the one whose distances to all others add up to the least. This is the *medoid*.

So the method needs no coordinates at all, only a table with the distance of each pair. Any distance will do, for example the number of letters that must be changed to turn one word into another.

- `medoid(D, members)` returns the number of the point among `members` whose distances to all members have the smallest sum, as an `int`. `D` is $(N, N)$, the distances of all points, and `members` is an array of point numbers.
- `k_medoids(D, medoids, rounds=100)` starts with the given medoids, $(K,)$, and repeats: each point goes to the nearest medoid, and then each group chooses its medoid anew. It stops when no medoid changes, or after `rounds` rounds. It returns `(labels, medoids)`: for each point the index $0$ to $K - 1$ of its nearest medoid, $(N,)$, and the medoids, $(K,)$, as point numbers.

`letters_apart(a, b)` in the starter is a distance for words.

### Example

Eight words with typing errors in them. From one start, both groups are found. From another one, with two words of the same kind, the method gets stuck. Then numbers with one that lies far outside: the mean runs away, and the medoid stays.

```python
words = ["kitten", "house", "kiten", "mouse", "houses", "sitten", "hose", "bitten"]
D = np.array([[letters_apart(a, b) for a in words] for b in words])
for start in ([0, 1], [0, 2]):
    labels, medoids = k_medoids(D, np.array(start))
    print(labels, [words[i] for i in medoids])
x = np.array([1.0, 2.0, 3.0, 4.0, 1000.0])
print(x.mean(), x[medoid(np.abs(x[:, None] - x), np.arange(5))])
```

```text output
[0 1 0 1 1 0 1 0] ['kitten', 'house']
[0 0 1 0 0 0 1 0] ['kitten', 'kiten']
202.0 3.0
```

### Rules

- Of several medoids at the same distance, the first one wins. Of several members with the same sum, the first in `members` wins.
- The labels that are returned belong to the medoids that are returned.
- A group may lose all its points if two medoids have the distance 0. It keeps its medoid then.
- `D` is symmetric with zeros on the diagonal. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a table inside the table</summary>

`D[np.ix_(members, members)]` holds the distances among the members only. What do its row sums say?

</details>

<details>
<summary>Hint 2: from the place to the number</summary>

`argmin` gives the place within `members`, and not the number of the point.

</details>

## Theory

### Why an outlier cannot drag it away

On a line, the point with the smallest sum of distances is the [median](evaluation-mean-regressor-baseline). If the outlier moves from 1,000 to 1,000,000, its distance to *each* candidate grows by the same amount, and the order of the candidates stays. The mean, which has the smallest sum of *squared* distances, moves with it.

### Why it comes to an end

Look at the sum of the distances of all points to their medoids. When a point goes to a nearer medoid, the sum falls. When a group chooses a better medoid, it falls again. There are only finitely many sets of $K$ points, and the sum never rises, so it stops.

It stops at a place where no single step helps, and that need not be the best one. As with k-means, one starts several times.

## Explanation

The medoid can be shown to somebody. "This group is like the word *kitten*" says more than a point in a space of 300 numbers. In a clustering of customers, each group is represented by a real one.

The price is the table. It has $N^2$ entries, which is 80 GB for 100,000 points, and each group must compare all its members with each other. K-means needs neither.

The version here moves all medoids at once and then assigns again. The older method, PAM, tries for each medoid to swap it with each other point, looks at the *total* cost, and gets stuck less often. It is slower, and newer versions of it make up for a good part of this.

If you have squared distances, take the root first. With squares, the medoid is the point closest to the mean, and the protection against outliers is gone.

## Afterwards

<details>
<summary>What does k-medoids need that k-means does not, and what can it do without?</summary>

It needs the distances of all pairs of points. It can do without coordinates and means, so it works for words or graphs.

</details>

<details>
<summary>Why does a point far outside hardly influence a medoid?</summary>

Its distance adds nearly the same amount to the sum of every candidate, so the order of the candidates does not change.

</details>
