---
name: dl-tensor-matmul
title: Matrix multiplication by hand
tags: [deep-learning, tensor-ops]
difficulty: Intermediate
---

## Statement

Every linear layer and every head of attention is a matrix multiplication, and most of the time a network needs is spent there. Each number of the result is one row of `a` times one column of `b`, added up:

$$c_{ij} = \sum_{k} a_{ik}\, b_{kj}$$

Write `matmul(a, b)` for a pair of matrices, for a batch of them, and for vectors.

| `a` | `b` | result | |
| --- | --- | --- | --- |
| `(m, n)` | `(n, p)` | `(m, p)` | two matrices |
| `(..., m, n)` | `(..., n, p)` | `(..., m, p)` | one product per matrix |
| `(n,)` | `(n, p)` | `(p,)` | a vector on the left is a row |
| `(m, n)` | `(n,)` | `(m,)` | a vector on the right is a column |
| `(n,)` | `(n,)` | `()` | both: a single number |

### Example

The 58 is the first row of `a` with the first column of `b`: `1 * 7 + 2 * 9 + 3 * 11`.

```python
a = np.array([[1, 2, 3], [4, 5, 6]])
b = np.array([[7, 8], [9, 10], [11, 12]])
print(matmul(a, b))
```

```text output
[[ 58  64]
 [139 154]]
```

### Rules

- Write the sum yourself, without `@`, `np.matmul`, `np.dot`, `np.einsum`, `np.tensordot`, `np.inner` or `np.vdot`. Loops are allowed, and the last hint leads to a way without them.
- The axes before the last two broadcast: `(8, 1, 2, 3)` with `(5, 3, 4)` gives `(8, 5, 2, 4)`, and `(8, 2, 3)` with `(3, 4)` gives `(8, 2, 4)`.
- Raise a `ValueError` when the rows of `a` and the columns of `b` differ in length. This holds for a length of 1 too: `(2, 1)` and `(3, 4)` have no product.

### Hints

<details>
<summary>Hint 1: one number first</summary>

Which slice of `a` and which slice of `b` belong to the number in row `i`, column `j`? What do you do with the two slices?

</details>

<details>
<summary>Hint 2: vectors are matrices too</summary>

Give a vector on the left the shape `(1, n)` and one on the right the shape `(n, 1)`. Then there is only one case left to compute. At the end, take away the axis that you added.

</details>

<details>
<summary>Hint 3: every row beside every column</summary>

Turn the columns of `b` into rows, and add an axis to each side, so that `(m, 1, n)` meets `(1, p, n)`. Broadcasting makes `(m, p, n)` out of them: for each pair of row and column, the `n` products. One sum is missing. With `...` in front of the last axes, the same line works for a batch.

</details>

## Explanation

Vectors become matrices first, so the product itself is a single expression. It puts each row beside each column and adds up the last axis.

The check of the lengths has to be written out. Broadcasting would stretch a row of length 1 along a column of length 3, and a mistake in the shapes would give numbers instead of an error.

All `m * p * n` products lie in memory before they are added up. For two matrices of 1,000 by 1,000 in `float64` that is 8 GB. The libraries behind NumPy and PyTorch do the same number of multiplications, but they work through blocks that fit into the processor's cache and keep only the running sums.

### Complexity

- Time: $O(m\,n\,p)$ for each pair of matrices.
- Space: $O(m\,n\,p)$ in this version, $O(m\,p)$ in a library.

## Afterwards

<details>
<summary>Which shapes come out of `(32, 10, 64) @ (64, 128)` and of `(32, 10, 64) @ (32, 64, 10)`?</summary>

`(32, 10, 128)`: the one matrix on the right serves all 32 of the batch. And `(32, 10, 10)`: each matrix of the batch has a partner of its own.

</details>

<details>
<summary>How many multiplications does the product of an `(m, n)` and an `(n, p)` matrix take?</summary>

`m * n * p`: there are `m * p` numbers in the result, and each is a sum of `n` products.

</details>
