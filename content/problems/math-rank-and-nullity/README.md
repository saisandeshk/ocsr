---
name: math-rank-and-nullity
title: Which columns say something new?
tags: [math, linear-algebra, rank]
difficulty: Intermediate
---

## Statement

A table with the price in euros, the price in cents, the shipping and the total has four columns, and two of them say something. The cents are a multiple of the euros, and the total is a sum. A linear model cannot be fitted to such a table in a single way, so one has to know which columns to throw out.

Go through the columns from the left. A column is *new* if it is no mixture of the ones before it. The number of new columns is the *rank* of the matrix.

Write `new_columns(A)`. `A` is $(M, N)$. Return the indexes of the new columns, as a list of `int` in increasing order.

### Example

The table above, with three orders. Columns 1 and 3 can be computed from the others.

```python
euros, shipping = np.array([2.0, 3.0, 9.0]), np.array([5.0, 4.0, 0.0])
A = np.column_stack([euros, 100 * euros, shipping, euros + shipping])
print(A)
print(new_columns(A))
```

```text output
[[  2. 200.   5.   7.]
 [  3. 300.   4.   7.]
 [  9. 900.   0.   9.]]
[0, 2]
```

### Rules

- A column of zeros is never new, since it is zero times anything.
- Floats are rounded, so a rest that should be 0 may be `1e-16`. Take everything up to `1e-9` in absolute value as 0. In the tests, all other rests are larger than `0.001`.
- `A` may have more rows than columns or more columns than rows, and may hold whole numbers. It is not changed.

### Hints

<details>
<summary>Hint 1: elimination shows it</summary>

Do [elimination](math-gaussian-elimination) on the rows. It keeps every relation between the columns: if a column was the sum of two others, it still is. When the rows are in order, which columns are the ones with a pivot?

</details>

<details>
<summary>Hint 2: a column without a pivot</summary>

In column $j$, you look for a number that is not 0, from the current row down. If there is none, the column is a mixture of those before it. Go on with the next column. Do you go on to the next row too?

</details>

## Theory

### Why the rows may be changed and the columns stay related

A mixture of columns that gives 0 is a vector $x$ with $Ax = 0$. Taking a multiple of one row away from another keeps every solution of this system. So the same mixtures of columns vanish before and after. In the staircase at the end, one can read them off: a column without a pivot has numbers only in the rows of the earlier pivots, and with these it can be put together.

### What is lost

Each column that is not new gives an $x \ne 0$ with $A x = 0$: that column minus its mixture. These $x$ form the *null space*. Its dimension is the number of columns that are not new, so

$$\text{rank} + \text{dimension of the null space} = N$$

An input can be moved along the null space, and the output does not notice. For a table of data, this means that many different weights give the same predictions.

## Explanation

The row index grows only when a pivot is found, and the column index in each step. A single index for both is the usual mistake. It works for every matrix in which nothing is redundant.

There is a shorter way that takes much more work: a column is new if the rank of the first $j + 1$ columns is larger than that of the first $j$.

With measured data, the question is never as clear as here. A column that is a mixture up to noise counts as new. So real programs look at the [singular values](math-svd) and ask how many of them are not small. `np.linalg.matrix_rank` does so, with a limit that depends on the largest one.

Which columns are thrown out depends on their order. If the total came first, the shipping would be the one that says nothing new. The rank is always the same.

## Afterwards

<details>
<summary>What is the rank of a matrix?</summary>

The number of columns that are no mixture of the ones before them. Counted by rows, it is the same number.

</details>

<details>
<summary>A table has 10 columns and rank 7. What does this say about the weights of a linear model?</summary>

There are three independent directions in which the weights can move without any change in the predictions, so the best weights are not unique.

</details>

<details>
<summary>During elimination, a column has no pivot. What do you do?</summary>

Go on with the next column and stay in the same row. The column is a mixture of the earlier ones.

</details>
