---
name: compiler-sparse-kernels
title: From how many zeros on does it pay to skip them? (CSR)
tags: [compilers, compression]
difficulty: Advanced
---

## Statement

A matrix that says which of a million pages links to which has a million times a million places, and nearly all of them hold 0. Nobody stores that. One keeps only what is not 0, in three arrays, row after row:

- `values`: the numbers that are not 0, from left to right in each row,
- `columns`: in which column each of them stands,
- `starts`: where in the two others each row begins. It has one entry more than there are rows: row $r$ lies from `starts[r]` up to `starts[r + 1]`, that one not included.

This is the form *CSR*, for *compressed sparse rows*. Write three functions.

- `to_csr(A)` turns an array $(R, C)$ into the tuple of these three.
- `times(csr, x)` returns the product of the matrix with `x`, $(C,)$, as an array $(R,)$.
- `most_stored(rows, columns, slower)` says when it pays. Values and indices take 4 bytes each. A product with a stored number takes as long as `slower` products in a full matrix, because its input has to be looked up. Return the pair of the largest number of values with which the short form needs no more memory than the full matrix, and the largest one with which it takes no more time.

### Example

The second row is empty, so it begins and ends at the same place. Below, a matrix of 1,000 by 1,000. The short form saves memory as soon as half of the numbers are 0. It saves time only when seven of eight are.

```python
A = np.array([[0, 5.0, 0, 2.0], [0, 0, 0, 0], [1.0, 0, 0, 3.0]])
csr = to_csr(A)
print(*csr)
print(times(csr, np.array([1.0, 10.0, 100.0, 1000.0])))
print(most_stored(1000, 1000, slower=8))
```

```text output
[5. 2. 1. 3.] [1 3 0 3] [0 2 2 4]
[2050.    0. 3001.]
(499499, 125000)
```

### Rules

- Rows can be empty, also the first and the last one.
- No loops over rows or numbers in Python. A matrix with a million rows that are nearly empty takes less than a second.
- Only the time for the stored numbers counts, not the one for the rows. The memory counts all three arrays.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: where does a row begin?</summary>

Behind everything that is stored of the rows before it. `np.count_nonzero(A, axis=1)` counts for each row, and a running sum adds up.

</details>

<details>
<summary>Hint 2: add up by row</summary>

All products at once are `values * x[columns]`. Which of them belong together? `np.repeat` can give each one the number of its row, and `np.bincount` with `weights` adds up what has the same number.

</details>

<details>
<summary>Hint 3: the memory</summary>

The full matrix has $4RC$ bytes. The short one has 8 for each stored number, and 4 for each entry of `starts`.

</details>

## Theory

### Two limits

With $k$ stored numbers the short form has $8k + 4(R + 1)$ bytes, and it wins below about $k = RC / 2$. So the index of a number costs as much as the number, and half of them have to be 0.

For the time, the limit is much lower. The full product reads its inputs one after the other and takes eight or sixteen of them in one instruction. The short one jumps through `x` wherever `columns` sends it. It can neither read ahead nor use the wide instructions well, and so each stored number costs as much as five to ten others. That is why a network from which half of the weights were taken out gets no faster in this form, while the matrix of the links, with ten links on each page, gets more than ten thousand times faster.

## Explanation

In a language that compiles, the product is two short loops: for each row, from `starts[r]` to `starts[r + 1]`, add `values[i] * x[columns[i]]`. An empty row needs no special case, since its loop never begins. In NumPy one gives each product the number of its row.

There is a function that looks made for this, `np.add.reduceat(products, starts[:-1])`. It has a trap: for an empty row it does not return 0 but the product that stands at this place, which belongs to a later row, and if the last row is empty, it raises an error. `np.bincount` has no such trouble.

`scipy.sparse.csr_matrix` has the same three arrays and calls them `data`, `indices` and `indptr`. If one needs columns quickly, as for the way back through a layer, the same form by columns is better, *CSC*. For patterns that the hardware knows there are [shorter ones](compiler-structured-sparsity), in which an index takes 2 bits and not 32.

## Afterwards

<details>
<summary>Which three arrays make up the form CSR, and what does the third one say?</summary>

The values that are not 0, their columns, and where each row begins in the two others. It has one entry more than there are rows, so that the end of the last row is known.

</details>

<details>
<summary>A matrix has half of its numbers at 0. Does a sparse product make it faster?</summary>

No. Each stored number costs as much as several others, because its input has to be looked up and the wide instructions are of little use. It pays from about 90% zeros on.

</details>
