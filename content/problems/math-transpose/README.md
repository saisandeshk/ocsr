---
name: math-transpose
title: Bought together
tags: [math, linear-algebra, transpose]
difficulty: Beginner
---

## Statement

A shop keeps a table with a row for each order and a column for each thing it sells. A 1 says that the thing was in the order. "Customers also bought" is hidden in there: how often were two things in the same order?

Turned over, the table has a row for each thing. The *transpose* $X^\top$ of $X$ has the rows of $X$ as its columns, $(X^\top)_{dn} = x_{nd}$. And the product of the two,

$$C = X^\top X, \qquad c_{ij} = \sum_n x_{ni}\, x_{nj}$$

counts at place $(i, j)$ the orders with both $i$ and $j$.

Write two functions.

`bought_together(X)` gets the table $(N, D)$ of zeros and ones and returns the counts, $(D, D)$.

`best_partner(X, item)` returns the index of the thing that was bought most often together with `item`, as an `int`.

### Example

Five orders, and four things: bread, butter, jam and a candle. On the diagonal stands how often each was sold. Butter goes best with bread.

```python
X = np.array([[1, 1, 0, 0], [1, 1, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0], [0, 0, 1, 0]])
print(bought_together(X))
print(best_partner(X, 1))
```

```text output
[[4 3 1 1]
 [3 3 1 0]
 [1 1 2 0]
 [1 0 0 1]]
0
```

### Rules

- The counts are whole numbers if the table holds whole numbers.
- A thing is not its own partner. Among equal ones, the lower index wins. There are at least two things.
- A thing that was never bought together with anything gets the thing with the lowest index that is not itself.
- Use no loop in Python. `X` is not changed.

### Hints

<details>
<summary>Hint 1: which way around</summary>

$X^\top X$ and $X X^\top$ both exist, and their shapes differ. Which one has a row for each thing? What does the other one count?

</details>

<details>
<summary>Hint 2: the largest one, but not itself</summary>

In the row of `item`, the number at the place of `item` itself is never smaller than the others. What could you write there, in a copy, so that `argmax` never picks it?

</details>

## Theory

### One entry, read as a dot product

The entry $c_{ij}$ is the dot product of column $i$ and column $j$ of $X$. With zeros and ones, a term is 1 only if both are 1. So the dot product counts the orders with both.

Turned the other way around, $X X^\top$ is $(N, N)$ and compares orders: how many things do two of them have in common? One table, two questions, and the place of the $\top$ decides which.

### Why the result is symmetric

For any product, $(AB)^\top = B^\top A^\top$: what is turned over last was done first. So

$$(X^\top X)^\top = X^\top (X^\top)^\top = X^\top X$$

A matrix that equals its transpose is called symmetric. Here it says that bread with butter is butter with bread.

## Explanation

In NumPy, `X.T` copies nothing. It is a [view](numpy-slicing-and-views) on the same numbers, read in another order. So turning over a table of a gigabyte costs nothing, and writing into `X.T` writes into `X`.

With counts alone, whatever sells well is everybody's partner. Shops therefore divide by how often the partner is sold at all, or take the cosine of the two columns. Both start from this same matrix.

$X^\top X$ is one of the most frequent expressions in this field. If the columns are centered, it is, divided by $N - 1$, the [covariance matrix](problem-100-pca-covariance). In the [normal equation](problem-46-linear-regression-normal-equation) it stands on the left side. A recommender factors it, and early word vectors were made from such a table of words in sentences.

## Afterwards

<details>
<summary>$X$ has a row for each example and a column for each feature. What does $X^\top X$ compare?</summary>

The features: entry $(i, j)$ is the dot product of the columns $i$ and $j$. $X X^\top$ compares the examples.

</details>

<details>
<summary>What is $(AB)^\top$?</summary>

$B^\top A^\top$, with the order turned around.

</details>

<details>
<summary>What does `X.T` cost for a large array in NumPy?</summary>

Nothing. It is a view on the same memory.

</details>
