---
name: eval-friedman-statistic
title: Four methods on ten data sets, and who really wins (Friedman, Nemenyi)
tags: [evaluation, statistics]
difficulty: Advanced
---

## Statement

A paper compares four methods on ten data sets and gives the mean accuracy of each. That mean is a strange thing. On one data set, everybody has 99 %, on another one 55 %, and a single data set on which one method collapses decides the ranking. *Ranks* are fairer: on each data set, the best method gets 1, the second one 2, and so on. Then one asks whether the mean ranks differ more than chance would explain.

`scores` is $(N, k)$: a row for each of $N$ data sets, a column for each of $k$ methods. Higher is better.

- `mean_ranks(scores)` returns the mean rank of each method, $(k,)$. Methods with equal scores on a data set share the mean of their places: two that are best together both get 1.5.
- `friedman(scores)` returns *Friedman's statistic* as a `float`, with the mean ranks $R_j$:

$$\chi^2_F = \frac{12 N}{k (k + 1)} \sum_{j=1}^{k} \Big( R_j - \frac{k + 1}{2} \Big)^2$$

If all methods are equally good, it is above 7.81 in only 5 % of all cases, for four methods. For 2 to 10 methods, the limits are in `LIMIT`.

- `different_pairs(scores)` returns the list of pairs `(i, j)`, $i < j$, whose mean ranks differ by at least the *critical difference* of Nemenyi. The list is sorted.

$$\text{CD} = q_k \sqrt{\frac{k (k + 1)}{6 N}}$$

$q_k$ is `Q[k]` in the starter. If Friedman's statistic is not above `LIMIT[k]`, nothing was shown at all, and the list is empty.

### Example

Method 3 has the best mean, thanks to a single data set on which the others fail. By the ranks it is the last.

```python
rng = np.random.default_rng(0)
hard = rng.uniform(0.6, 0.95, size=(10, 1))
scores = hard + [0.03, 0.02, 0.0, -0.02] + 0.008 * rng.normal(size=(10, 4))
scores[4] = [0.32, 0.31, 0.30, 0.90]
print(scores.mean(axis=0).round(3), mean_ranks(scores))
print(round(friedman(scores), 2), LIMIT[4], different_pairs(scores))
print(different_pairs(scores[:4]))
```

```text output
[0.764 0.757 0.733 0.779] [1.1 2.1 3.2 3.6]
22.92 7.81 [(0, 2), (0, 3), (1, 3)]
[(0, 3)]
```

### Rules

- $2 \le k \le 10$ and $N \ge 1$.
- A difference counts as reached if it is at most `1e-9` below CD.
- The pairs hold whole numbers of Python. `scores` is not changed.

### Hints

<details>
<summary>Hint 1: a rank by counting</summary>

The rank of a method on a data set is 1 plus the number of methods that are better, plus half the number of *other* methods that are equally good. With `scores[:, :, None]` and `scores[:, None, :]`, NumPy compares all methods of a data set with each other.

</details>

<details>
<summary>Hint 2: which way around?</summary>

The highest score gets the smallest rank. Test it with one row such as `[0.9, 0.5, 0.7]`: the ranks are 1, 3 and 2.

</details>

## Theory

### Where the statistic comes from

If the methods were equal, each order would be equally likely on each data set. The rank of a method would be a random number from 1 to $k$, with the mean $\frac{k+1}{2}$ and the variance $\frac{k^2 - 1}{12}$. The mean over $N$ data sets has a variance that is $N$ times smaller. The statistic measures the squared distances of the mean ranks from the middle in this unit. A factor $\frac{k - 1}{k}$ comes in because the ranks of a row always add up to the same number, so only $k - 1$ of them are free. That is why the limits are those of the $\chi^2$ distribution with $k - 1$ degrees.

### Two steps, for a reason

With ten methods there are 45 pairs. If each is tested on its own at the 5 % level, [two of them look like a hit](math-statistical-significance-p-values) even if all methods are equal. Friedman asks one question about all of them together. Only if the answer is yes does one look for the pairs, with a limit that is wide enough for *all* pairs at once. That is what $q_k$ takes care of.

## Explanation

With all ten data sets, methods 0 and 1 are better than the last one, and 0 is also better than 2. That 0 is better than 1 has not been shown, although it is ahead nearly everywhere. The critical difference for ten data sets is 1.48 ranks, and that is a lot. With the first four data sets alone, it is 2.35, and only the first and the last method can be told apart.

Ranks throw away how *large* the differences are. That is the protection against a single odd data set, and it has a price: small and large advantages count the same.

If one compares only a new method with several older ones, and not all with all, there are fewer pairs, and less strict limits are enough. For two methods, one takes [McNemar](evaluation-mcnemar-test) or a [paired test](eval-paired-t-statistic).

The usual picture for this result is the *critical difference diagram*: the methods on a line at their mean ranks, and a bar over all that cannot be told apart. The procedure is from a paper by Janez Demšar from 2006. Today many prefer to give the size of the differences with an interval.

## Afterwards

<details>
<summary>Why does one compare methods over many data sets by ranks and not by mean scores?</summary>

A single data set with an extreme difference can decide the mean. In the ranks, each data set has the same say.

</details>

<details>
<summary>What does Friedman's test ask, and what is asked only afterwards?</summary>

Whether the methods differ at all. Only if so, which pairs do, with a limit that takes the number of pairs into account.

</details>

<details>
<summary>How does the critical difference change with four times as many data sets?</summary>

It is halved.

</details>
