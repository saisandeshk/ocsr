---
name: ensembles-bagging
title: Many trees from one set of data
tags: [machine-learning, ensembles, bootstrap]
difficulty: Beginner
---

## Statement

A deep [decision tree](decision-trees-best-split-minimal-tree) follows every accident in its data. Change a few rows, and a different tree comes out. *Bagging* makes use of this: it grows many trees on data that differ a little, and lets them vote. Where the trees follow a rule, they agree. Where they follow accidents, each follows other ones, and they cancel out.

The different data come from a single set, by drawing. A *bootstrap sample* takes as many rows as there are, at random, and puts each one back after it was drawn. So some rows are in it twice or more often, and others not at all.

Write two functions.

`bootstrap_sample(input, labels, seed=None)` returns such a sample as a pair `(input, labels)` of the same shapes, $(N, D)$ and $(N,)$.

`train_random_forest(input, labels, n_trees, max_depth, seed=None)` returns a list of `n_trees` trees, each grown on a bootstrap sample of its own. The starter brings `build_tree(input, labels, max_depth)` along.

### Example

Row 3 and row 1 were drawn twice, row 2 and row 4 not at all. In the third of the trees' samples, all rows have the label 1, so that tree asks nothing.

```python
X = np.arange(6.0)[:, None]
y = np.array([0, 0, 0, 1, 1, 1])
rows, labels = bootstrap_sample(X, y, seed=0)
print(rows[:, 0], labels)
for tree in train_random_forest(X, y, n_trees=3, max_depth=1, seed=0):
    print(tree.get("threshold"))
```

```text output
[5. 3. 3. 1. 1. 0.] [1 1 1 0 0 0]
2.0
2.0
None
```

### Rules

- Get your source of chance with `np.random.default_rng(seed)`, and draw the $N$ row numbers with one call `integers(0, N, size=N)`. So the same seed always gives the same sample.
- `seed` can be a number, `None`, or a generator that exists already. `default_rng` takes all three, and it gives a generator back as it is.
- Each tree needs a sample of its own, and yet the same `seed` has to give the same forest. The first tree of a forest with the seed 0 gets the sample of `bootstrap_sample(input, labels, seed=0)`.

### Hints

<details>
<summary>Hint 1: rows and labels together</summary>

The label of a row has to stay with it. Draw row numbers, once, and use them for both arrays.

</details>

<details>
<summary>Hint 2: the same seed for every tree?</summary>

If you pass `seed` on to `bootstrap_sample` in each round, what does each round draw? Make one generator before the loop, and hand it on.

</details>

## Theory

### How many rows are in a sample

A row is missed by one draw with the probability $1 - \frac{1}{N}$, and by all $N$ draws with $\left(1 - \frac{1}{N}\right)^N$. For large $N$ this comes near $\frac{1}{e} = 0.368$. So each tree sees about 63% of the rows, and the other 37% can serve to [test it](ensembles-random-forest-regression-oob).

### Why many trees are better than one

Take the mean of $B$ predictions, each with the variance $\sigma^2$, of which any two have the correlation $\rho$. Its variance is

$$\rho \sigma^2 + \frac{1 - \rho}{B} \sigma^2$$

With more trees, the second part goes to 0. The first one stays. It is what the trees have in common, since all of them have seen mostly the same rows. More trees never harm, but from some number on they bring nothing. Then it only helps to make the trees more different.

## Explanation

The trap is the seed. With `bootstrap_sample(input, labels, seed)` inside the loop, every tree gets the same rows, and a hundred equal trees vote like one. Nothing fails, and the forest is only no better than a tree. One generator for all rounds goes on where the last draw ended.

What you have built is bagging, short for *bootstrap aggregating*. A *random forest* goes one step further to make its trees more different: at each question, a tree may only choose among a few features, drawn at random, often $\sqrt{D}$ of them. Otherwise one strong feature would be the first question of nearly every tree. In scikit-learn these are `BaggingClassifier` and `RandomForestClassifier`.

Each tree is grown without the others, so a forest can be trained on many cores at once.

## Afterwards

<details>
<summary>What is a bootstrap sample?</summary>

As many rows as the data have, drawn at random with each one put back. Some come up several times, and about 37% not at all.

</details>

<details>
<summary>Why does a vote of many deep trees do better than one of them?</summary>

Each tree also follows accidents in its data. The accidents differ from tree to tree and cancel out in the vote, while the rules are the same in all of them.

</details>

<details>
<summary>What does a random forest do that plain bagging does not?</summary>

At each question it only lets the tree choose among a few features drawn at random. This makes the trees more different, and their mistakes cancel out better.

</details>
