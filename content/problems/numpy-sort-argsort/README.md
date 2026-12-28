---
name: numpy-sort-argsort
title: Who is third, if two are second? (ranks from a sort)
tags: [numpy, sorting, statistics]
difficulty: Intermediate
---

## Statement

`np.argsort` answers: "who stands at the first place, who at the second?" Often one wants the opposite: "at which place does each one stand?" The well-known trick is to call `argsort` twice. It is right as long as no two are equal. With equal ones, it gives the better place to whoever stands further ahead in the array, and that is chance.

In sports, equal ones share the better place, and the places after them stay free: 1, 2, 2, 4. In statistics, equal ones share the *mean* of their places: 1, 2.5, 2.5, 4. With such ranks one can measure whether two columns rise together, without asking whether it is along a straight line.

Write three functions for arrays of shape $(N,)$.

- `places(scores)` returns the place of each one in the way of sports, as whole numbers. The highest score has the place 1.
- `mean_ranks(x)` returns the ranks in the way of statistics, as floats. The *smallest* value has the rank 1.
- `spearman(x, y)` returns the correlation of the mean ranks of `x` with those of `y`.

### Example

```python
points = np.array([70, 90, 80, 80, 50])
print("twice:", (-points).argsort().argsort() + 1)
print("sport:", places(points))
print("ranks:", mean_ranks(points))

x = np.arange(1, 11)
y = np.exp(x)
print("in a line:", np.corrcoef(x, y)[0, 1].round(3),
      " in order:", round(spearman(x, y), 3))
```

```text output
twice: [4 1 2 3 5]
sport: [4 1 2 2 5]
ranks: [2.  5.  3.5 3.5 1. ]
in a line: 0.717  in order: 1.0
```

### Rules

- Without a loop over the elements, and in about $N \log N$ steps.
- `scipy.stats` has all of this. Do it without.
- For `spearman`, neither array is constant. The inputs are not changed.

### Hints

<details>
<summary>Hint 1: how many are better?</summary>

The place in sports is one more than the number of those who are strictly better. In a sorted array, `np.searchsorted` finds such a number for all at once.

</details>

<details>
<summary>Hint 2: the mean of the places of equal ones</summary>

If $a$ values are smaller than $x$ and $b$ are smaller or equal, then the equal ones have the places $a + 1$ to $b$. What is the mean of these?

</details>

## Theory

### Two ways to see one order

If `order = a.argsort()`, then `order[0]` is the number of the smallest element. The ranks are the *inverse* of this: `rank[order[0]] = 0`, `rank[order[1]] = 1` and so on. `rank[order] = np.arange(N)` does this in one line, and is faster than a second sort. That the second `argsort` gives the same is a small theorem: sorting a permutation is inverting it.

### Why ranks?

A rank forgets how far apart two values are and keeps who is ahead. So one wild value cannot do much: whether the largest income is a million or a billion, it has the last rank. And stretching or bending an axis changes nothing, as long as the order stays. In the example, the correlation along a line is 0.72, though $y$ is known exactly from $x$. The ranks see it: 1.

## Explanation

The share of equal values is large in practice: grades, stars, whole minutes. Whoever ranks them with two calls of `argsort` gets results that change if the rows are in another order. In a leaderboard for models, two models with the same score then have different places, and the first one tells everybody.

Many tests of statistics work with the mean ranks: that of Wilcoxon, that of Mann and Whitney, that of Friedman. And [the area under the ROC curve](eval-auc-rank-statistic) is nothing else than the mean rank of the positive examples, moved and scaled.

To get only the best ten of a million, nobody has to sort: `np.argpartition` puts the ten largest to the end, in no particular order, and then one sorts these ten.

## Afterwards

<details>
<summary>What is the difference between argsort and the ranks?</summary>

Argsort says for each place who stands there. The rank says for each element at which place it stands. One is the inverse of the other.

</details>

<details>
<summary>What does Spearman's correlation measure, and when does one use it?</summary>

Whether two columns rise together, in any shape and not only along a line. It works with ranks, so single wild values hardly matter.

</details>
