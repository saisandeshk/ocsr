---
name: bayes-chow-liu-tree
title: Who hangs on whom? The best tree of dependencies (Chow-Liu)
tags: [graphical-models, information-theory, trees]
difficulty: Advanced
---

## Statement

Ten yes-or-no questions have 1,024 possible combinations of answers, and with thirty questions there are a billion. Nobody has enough data to count how frequent each one is. If one assumes that all questions are independent, thirty numbers are enough, and much is lost. Between the two lies a *tree*: each column may depend on one other column.

$$P(x) = \prod_i P(x_i \mid x_{\text{parent}(i)})$$

Which tree loses the least? Chow and Liu found in 1968 that the answer is short. Compute the [mutual information](math-mutual-information) of each pair of columns: how many bits one tells about the other. Then take the tree that connects all columns and has the largest *sum* of bits along its edges.

- `chow_liu_tree(X)` returns the edges of this tree as a sorted list of pairs `(i, j)` with `i < j`. `X` is $(N, D)$ and holds whole numbers, any number of different values in each column.
- `total_bits(X, edges)` returns the sum of the bits along the edges, as a `float`.

To find the tree, go through the pairs from the most bits to the fewest, and take each pair whose columns are not connected yet by those that were taken before.

`bits_about(x, y)` returns the mutual information of two columns, and is there for you.

### Example

A rumor goes from person 2 to 0, from 0 to 3, and from 3 to 1. Each passes it on wrongly in one of ten cases. Persons 2 and 1 agree as well, though they never spoke to each other. The tree finds out who heard it from whom. Person 4 knows nothing of it, and is hung somewhere, because a tree connects everybody.

```python
rng = np.random.default_rng(0)
wrong = lambda: rng.random(2000) < 0.1
X = np.zeros((2000, 5), dtype=int)
X[:, 2] = rng.integers(0, 2, 2000)
X[:, 0] = X[:, 2] ^ wrong()
X[:, 3] = X[:, 0] ^ wrong()
X[:, 1] = X[:, 3] ^ wrong()
X[:, 4] = rng.integers(0, 2, 2000)
print(np.array([[bits_about(a, b) for a in X.T] for b in X.T]).round(2))
edges = chow_liu_tree(X)
print(edges, round(total_bits(X, edges), 2))
```

```text output
[[1.   0.29 0.49 0.52 0.  ]
 [0.29 1.   0.17 0.51 0.  ]
 [0.49 0.17 1.   0.28 0.  ]
 [0.52 0.51 0.28 1.   0.  ]
 [0.   0.   0.   0.   1.  ]]
[(0, 2), (0, 3), (1, 3), (1, 4)] 1.51
```

### Rules

- The tree always has $D - 1$ edges, even if some of them carry hardly any bits. With one column, the list is empty.
- If two pairs have exactly the same number of bits, any order between them is right.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: which columns are connected?</summary>

Give each column a group number, at first its own. When you take a pair, all members of the one group get the number of the other. When may a pair not be taken?

</details>

<details>
<summary>Hint 2: the order</summary>

`itertools.combinations(range(D), 2)` gives all pairs. `sorted(pairs, key=..., reverse=True)` puts them in order. Compute the bits of each pair only once.

</details>

## Theory

### Why the sum of the bits decides

How good a tree is can be measured by how likely it makes the data. The mean logarithm of the probability of a row under a tree is

$$\sum_i \text{mean of} \log_2 P(x_i \mid x_{\text{parent}(i)}) = \sum_i \big( I(x_i; x_{\text{parent}(i)}) - H(x_i) \big)$$

because the entropy of a column, given its parent, is its own entropy minus what the parent tells about it. The entropies $H(x_i)$ are the same for every tree. So the likelihood is largest where the sum of the bits is.

### Why one may be greedy

To take the best pair first and never regret it is wrong for most problems. For trees it is right. Suppose that the pair with the most bits is not in the best tree. Put it in, and a circle arises. Remove any other edge of this circle, and it is a tree again, with at least as many bits. The same argument holds for each further pair. This is Kruskal's method for the cheapest network of roads between towns, with the most expensive one instead.

## Explanation

Persons 2 and 1 share 0.17 bits, and yet there is no edge between them, because the way 2, 0, 3, 1 explains it. That is the use of the method: it separates what hangs together *directly* from what hangs together by way of others.

It cannot say who told whom. The chain 2, 0, 3, 1 and the chain 1, 3, 0, 2 give the same probabilities, so the edges have no direction. Nor does an edge prove a cause.

And there is something that no tree of pairs can see. Let `c` be 1 if exactly one of `a` and `b` is. Each pair of the three has 0 bits, though two of them determine the third. Then the tree says that nothing hangs on anything. If you suspect such a thing, look at [three columns at a time](feature-selection-relief-weights).

The tree can be used as a classifier: put the label into the middle, and let each column hang on the label *and* one other column. This is called a tree-augmented naive Bayes, and it repairs a part of what is [naive](instance-based-probabilistic-naive-bayes-bernoulli) about the ordinary one.

## Afterwards

<details>
<summary>Which tree of dependencies fits the data best?</summary>

The one with the largest sum of mutual information along its edges.

</details>

<details>
<summary>Two columns are clearly related, and yet the tree has no edge between them. Why?</summary>

Their relation is explained by a way through other columns that have more bits in common.

</details>

<details>
<summary>Which kind of dependence stays invisible for it?</summary>

One that appears only in three or more columns together, such as "exactly one of a and b". Each pair has 0 bits.

</details>
