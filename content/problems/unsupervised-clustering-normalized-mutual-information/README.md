---
name: unsupervised-clustering-normalized-mutual-information
title: A score that rewards cutting everything to pieces (NMI)
tags: [clustering, evaluation, information-theory]
difficulty: Intermediate
---

## Statement

If somebody tells you in which cluster a point is, how much do you know about its true group? This is the [mutual information](math-mutual-information) of the two labelings. To get a number between 0 and 1, one divides it by the mean of both entropies:

$$\text{NMI} = \frac{I(A; B)}{\frac{1}{2}\big(H(A) + H(B)\big)}, \qquad I(A; B) = H(A) + H(B) - H(A, B)$$

It is the score that most papers on clustering report. And it has a flaw that anybody can exploit: the more clusters, the higher it gets, even if they are drawn at random. If each point is a cluster of its own, every cluster is pure, and knowing the cluster tells everything about the group.

So one measures what chance gives, and subtracts it.

- `nmi(a, b)` returns the NMI as a `float`. `a` and `b` are $(N,)$, with labels of any kind.
- `chance_level(a, b, tries, rng)` shuffles `b` with `rng.permutation(b)`, `tries` times, and returns the mean NMI of `a` with these shuffled labels.
- `above_chance(a, b, tries, rng)` returns $\dfrac{\text{NMI} - c}{1 - c}$ with the chance level $c$: 0 for luck, and 1 for the right groups.

### Example

A hundred points in ten groups. The first clustering is honest: ten clusters, and 40 % of the points are in a random one. The others know nothing at all.

```python
rng = np.random.default_rng(0)
truth = np.repeat(np.arange(10), 10)
clusterings = {
    "honest": np.where(rng.random(100) < 0.6, truth, rng.integers(0, 10, 100)),
    "10 at random": rng.integers(0, 10, 100),
    "80 at random": rng.integers(0, 80, 100),
    "each alone": np.arange(100),
}
for name, labels in clusterings.items():
    corrected = above_chance(truth, labels, 200, rng)
    print(name, round(nmi(truth, labels), 2), round(corrected, 2) + 0.0)
```

```text output
honest 0.47 0.33
10 at random 0.21 0.0
80 at random 0.53 -0.01
each alone 0.67 0.0
```

### Rules

- If both labelings have a single cluster, both entropies are 0. The NMI is 1 then.
- Rounding must not give a value below 0 or above 1.
- If the chance level is 1 (up to `1e-12`), `above_chance` returns 0.
- The base of the logarithm does not matter. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: three entropies</summary>

Each needs only the sizes of some groups. $H(A, B)$ is the entropy of the *pairs* of labels. How can you number the pairs?

</details>

<details>
<summary>Hint 2: the numbers of labels</summary>

`np.unique(a, return_inverse=True)[1]` replaces labels of any kind by numbers from 0. Two such numbers can be combined into one, as with the digits of a number.

</details>

## Theory

### Why chance is above 0

With $N$ points and many clusters, each cluster has a few members. Put three random points together, and by accident they rarely spread evenly over ten groups. A cluster of one point is always pure. For random labelings with $K$ and $L$ clusters, the expected mutual information is about

$$\frac{(K - 1)(L - 1)}{2N}$$

as long as this is small. It falls with the number of points and grows with the number of clusters. For 100 points, 10 groups and 10 clusters, that is 0.4 out of $\ln 10 = 2.3$, so the NMI is near 0.2 for pure luck.

## Explanation

In the example, eighty random clusters get about as much as the honest clustering, and a cluster for each point gets even more. After the correction, only the honest one is left.

So never compare the NMI of clusterings with different numbers of clusters. This happens a lot: somebody plots it over $k$ and picks the highest point.

The correction by shuffling is the same idea as in every [permutation test](problem-84-feature-importance-from-splits): destroy the connection, keep everything else, and see what remains. For the NMI, the mean over all shuffles can also be computed exactly, and scikit-learn has it as `adjusted_mutual_info_score`. The [adjusted Rand index](unsupervised-clustering-adjusted-rand) corrects a count of pairs in the same way, with a formula of one line.

NMI and ARI disagree in one respect. The ARI counts pairs, so large groups dominate it. The mutual information gives small groups more weight.

## Afterwards

<details>
<summary>What happens to the NMI if a random clustering has more and more clusters?</summary>

It rises. Small clusters are pure by accident, and with one cluster for each point the score is higher than for many honest clusterings.

</details>

<details>
<summary>How do you find out what chance gives for such a score?</summary>

Shuffle one of the labelings many times, and take the mean score. Sizes and numbers of the clusters stay as they are.

</details>
