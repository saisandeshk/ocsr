---
name: unsupervised-clustering-adjusted-rand
title: 90 % agreement by pure chance (Rand index, adjusted)
tags: [clustering, evaluation, statistics]
difficulty: Intermediate
---

## Statement

A clustering calls its groups 0, 1, 2, and the truth calls them cat, dog and bird. One cannot count how many labels are right, because the names mean nothing. What one can compare are *pairs*: are these two points together, yes or no? The *Rand index* is the share of all pairs on which both clusterings give the same answer.

It sounds sensible, and it is nearly useless. With ten groups, most pairs are apart in any clustering, so even random labels agree on 80 or 90 %. The *adjusted* Rand index subtracts what chance would give:

$$\text{ARI} = \frac{S - E}{\frac{1}{2}(A + B) - E}, \qquad E = \frac{A \cdot B}{\binom{N}{2}}$$

$A$ is the number of pairs that are together in the first clustering, $B$ that for the second one, and $S$ the number of pairs that are together in both. It is 1 for the same groups and 0 on average for random ones.

- `rand_index(a, b)` returns the share of pairs, as a `float`.
- `adjusted_rand_index(a, b)` returns the ARI, as a `float`.

`a` and `b` are $(N,)$, with labels of any kind.

### Example

A hundred points in ten groups of ten. First the right groups under other names. Then labels drawn at random, with 2, 10 and 50 groups.

```python
truth = np.repeat(np.arange(10), 10)
print(rand_index(truth, 9 - truth), adjusted_rand_index(truth, 9 - truth))
rng = np.random.default_rng(0)
for k in (2, 10, 50):
    tries = [rng.integers(0, k, size=100) for _ in range(200)]
    both = [[rand_index(truth, t), adjusted_rand_index(truth, t)] for t in tries]
    print(k, np.mean(both, axis=0).round(2) + 0.0)
```

```text output
1.0 1.0
2 [0.5 0. ]
10 [0.83 0.  ]
50 [0.89 0.  ]
```

### Rules

- A pair consists of two different points, and is counted once. $N \ge 2$.
- If the denominator is 0, both clusterings have all points in one group, or both have each point alone. Return 1.
- The tests call `adjusted_rand_index` with a million points. A table of all pairs would not fit into memory. Count with the sizes of the groups instead.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: pairs from sizes</summary>

A group with $n$ members has $\binom{n}{2} = \frac{n(n-1)}{2}$ pairs that are together. So $A$ needs only the sizes of the groups in `a`. For $S$: which points are together in *both* clusterings?

</details>

<details>
<summary>Hint 2: groups of two labels</summary>

`np.unique(a, return_inverse=True)[1]` numbers the labels from 0. With `i` and `j` from both clusterings, `i * (j.max() + 1) + j` is one number for each combination.

</details>

<details>
<summary>Hint 3: the Rand index from the same three numbers</summary>

Both agree on a pair if it is together in both, $S$, or apart in both. How many pairs are apart in both, if $A$ and $B$ are together in one of them?

</details>

## Theory

### What chance gives

Keep the sizes of the groups and shuffle the labels of `b`. A pair is together in `a` with the probability $A / \binom{N}{2}$, and in `b` with the probability $B / \binom{N}{2}$. After shuffling, these have nothing to do with each other, so the expected number of pairs that are together in both is

$$E = \binom{N}{2} \cdot \frac{A}{\binom{N}{2}} \cdot \frac{B}{\binom{N}{2}} = \frac{A B}{\binom{N}{2}}$$

The best possible $S$ is taken as the mean of $A$ and $B$. The ARI says which part of the way from chance to perfect was covered.

## Explanation

The Rand index of random labels *grows* with the number of groups, since more and more pairs are apart in both. Whoever compares clusterings with different numbers of groups by it will always choose the one with more. The adjusted one stays at 0, whatever the number is.

A negative ARI is possible and rare: the clusterings agree less than chance would let them. For two groups of two, split the other way around, it is $-0.5$.

An ARI of 0.5 does not mean that half of the points are right. Look at the table of counts to see what happened: whether one group was split, or two were merged. The number treats both alike.

All of this needs a truth to compare with, or a second clustering. The second use is underrated: cluster two random halves of the data, or start twice from another place, and compare. If the ARI between the runs is low, the groups are an accident. Without anything to compare with, there is the [silhouette](unsupervised-silhouette-score).

## Afterwards

<details>
<summary>Why does one compare pairs of points and not labels when judging a clustering?</summary>

The names of the groups are arbitrary. Whether two points are together does not depend on names.

</details>

<details>
<summary>What is wrong with the plain Rand index?</summary>

With many groups, most pairs are apart in any clustering. Random labels reach 80 to 90 %.

</details>

<details>
<summary>What does an adjusted Rand index of 0 mean?</summary>

As much agreement as random labels with the same group sizes would have.

</details>
