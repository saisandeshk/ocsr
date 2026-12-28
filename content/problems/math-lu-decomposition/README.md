---
name: math-lu-decomposition
title: The work once, the answers many times
tags: [math, linear-algebra, linear-systems]
difficulty: Intermediate
---

## Statement

An engineer computes how a bridge bends under a truck, then under two, then under wind. The bridge, the matrix $A$, stays the same. Only the load $b$ changes. [Elimination](math-gaussian-elimination) would do the same expensive work on $A$ each time.

So one keeps what elimination does. $U$ is the triangle that is left at the end. $L$ holds the multiples: in row $i$ and column $k$ stands how often row $k$ was taken away from row $i$. Its diagonal is 1, and above it are zeros. Then

$$A = L U$$

and a new right side costs only two walks through a triangle.

Write two functions.

`lu_decompose(A)` returns the pair `(L, U)` for an $(N, N)$ matrix, without exchanging any rows.

`lu_solve(L, U, b)` returns the $x$ with $L U x = b$. `b` and `x` are $(N,)$.

### Example

Two times row 1 is taken away from row 2, and the 2 is kept in $L$. After that, two loads need no elimination.

```python
A = np.array([[2.0, 1.0], [4.0, 5.0]])
L, U = lu_decompose(A)
print(L)
print(U)
for b in ([3.0, 9.0], [0.0, 3.0]):
    print(lu_solve(L, U, np.array(b)))
```

```text output
[[1. 0.]
 [2. 1.]]
[[2. 1.]
 [0. 3.]]
[1. 1.]
[-0.5  1. ]
```

### Rules

- The matrices are such that no pivot is 0 or tiny, so no rows have to change places.
- Use nothing from `np.linalg`.
- Nothing that is passed in gets changed, and `A` may hold whole numbers.

### Hints

<details>
<summary>Hint 1: write down what you do</summary>

Do the elimination as usual, on a copy. Each time you take a multiple of row $k$ away from row $i$, there is a number that you would normally forget. Where does it belong?

</details>

<details>
<summary>Hint 2: two triangles, two walks</summary>

Call $Ux = y$. Then $L y = b$, and its first equation has a single unknown. In which direction do you go through $L$, and in which through $U$?

</details>

## Theory

### Why the multiples give back the matrix

After the elimination, row $i$ of $U$ is row $i$ of $A$ minus multiples of the rows above, and these were already rows of $U$ when they were taken away:

$$u_i = a_i - \sum_{k < i} \ell_{ik}\, u_k \quad\Longleftrightarrow\quad a_i = u_i + \sum_{k < i} \ell_{ik}\, u_k$$

The right side is row $i$ of $L U$, if the diagonal of $L$ is 1.

### What it saves

The elimination takes about $\frac{1}{3} N^3$ multiplications, and the two walks take $N^2$ together. For 1,000 unknowns, a further load costs three hundred times less than the first one.

## Explanation

Nobody computes $A^{-1}$ to solve many systems. The inverse takes three times as much work as $L$ and $U$, a product with it costs the same as the two walks, and the result is usually less exact.

`L[i, k]` gets the multiple as it is, not with a minus. The minus belongs to the step, and $L$ undoes the step.

Programs that have to deal with any matrix exchange rows and also keep their order: $PA = LU$ with a matrix $P$ that sorts the rows. `scipy.linalg.lu_factor` and `lu_solve` work this way, and store both triangles in one array, since the diagonal of $L$ is known.

From $U$ one also gets the determinant. It is the product of the pivots on the diagonal, because each step leaves it as it is.

## Afterwards

<details>
<summary>What do $L$ and $U$ hold?</summary>

$U$ is the triangle that elimination ends with. $L$ holds the multiples with which rows were taken away, with ones on its diagonal.

</details>

<details>
<summary>You have to solve $Ax = b$ for a thousand different $b$. How?</summary>

Decompose $A$ once, and then walk through the two triangles for each $b$. That takes $N^2$ steps each and not $N^3$.

</details>

<details>
<summary>How do you solve $LUx = b$?</summary>

First $Ly = b$ from the top down, then $Ux = y$ from the bottom up.

</details>
