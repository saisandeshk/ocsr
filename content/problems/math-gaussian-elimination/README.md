---
name: math-gaussian-elimination
title: Elimination, and the small number that ruins it
tags: [math, linear-algebra, linear-systems]
difficulty: Intermediate
---

## Statement

Bridges, power grids, weather, the fit of a curve: in the end, there is a system $A x = b$ with as many equations as unknowns. The method is two thousand years old. Take multiples of the first equation away from the others until $x_1$ is only in the first one. Then do the same with $x_2$ below the second one, and so on. The last equation has a single unknown, and from there one goes back up.

The number by which one divides, at place $(k, k)$ in step $k$, is called the *pivot*. If it is 0, the method stops. If it is tiny, it goes on and gives a wrong answer. Both have the same cure: before each step, look at column $k$ from row $k$ down, and bring the row with the largest absolute value there to the top.

Write `solve_linear(A, b)`. `A` is $(N, N)$ and `b` is $(N,)$. Return $x$, $(N,)$.

### Example

The first system is one that can be checked in the head. The second is nearly $x_2 = 1$, $x_1 + x_2 = 2$. Without exchanging the rows, floats give 0 for $x_1$ in place of 1.

```python
A = np.array([[2.0, 1.0], [4.0, -1.0]])
print(solve_linear(A, np.array([5.0, 1.0])))
A = np.array([[1e-20, 1.0], [1.0, 1.0]])
print(solve_linear(A, np.array([1.0, 2.0])))
```

```text output
[1. 3.]
[1. 1.]
```

### Rules

- If the best pivot of a step is not larger than `1e-12` in absolute value, there is no single solution. Raise a `ValueError`.
- Use nothing from `np.linalg`.
- `A` and `b` may hold whole numbers, and are not changed.

### Hints

<details>
<summary>Hint 1: keep both sides together</summary>

What is done to a row of $A$ must also be done to its number in $b$. You need not write this twice if $b$ stands in the same array, as one more column.

</details>

<details>
<summary>Hint 2: one step</summary>

In step $k$, row $i$ below it loses a multiple of row $k$. Which multiple makes its entry in column $k$ zero?

</details>

<details>
<summary>Hint 3: the way back</summary>

The last row reads $u_{nn} x_n = c_n$. In the row above, $x_n$ is already known. For row $i$, take what is known to the right side, and divide.

</details>

## Theory

### Why nothing changes

Exchanging two equations, or taking a multiple of one away from another, keeps every solution. It can also be undone, so no new solutions come in. So the system with the triangle has the same solution as the one at the beginning.

### Why a small pivot is bad

In the second example, the multiple is $\frac{1}{10^{-20}} = 10^{20}$. The second row becomes

$$(1 - 10^{20})\, x_2 = 2 - 10^{20}$$

A float has 16 digits, so both numbers are rounded to $-10^{20}$. The 1 and the 2 of the original row are gone, and with them everything that this equation said. After the exchange, the multiple is $10^{-20}$, and what gets lost is not worth mentioning.

With the largest entry on top, all multiples are at most 1. The numbers in the rows then grow slowly, in practice hardly at all.

## Explanation

The loop over the rows below can also be written without a loop, as an outer product of the multiples with the row on top. For large systems that is much faster.

`rows[[k, best]] = rows[[best, k]]` exchanges two rows, since the right side makes a copy first. Writing `a, b = b, a` with two rows of an array does not work: both are views, and one of them is overwritten before it is read.

The work grows with $N^3$: there are $N$ steps, and each one touches up to $N^2$ numbers. `np.linalg.solve` does exactly this, with the same exchange of rows, in a compiled program and in blocks that fit into the cache.

## Afterwards

<details>
<summary>What is a pivot, and why does one exchange rows before each step?</summary>

The number by which a step divides. The largest one in the column is brought to the top, because dividing by a tiny one makes the rounding errors huge.

</details>

<details>
<summary>How does the work of elimination grow with the number of unknowns?</summary>

With its third power. Twice as many unknowns take eight times as long.

</details>

<details>
<summary>Why does taking a multiple of one equation away from another not change the solutions?</summary>

Every solution of the old system solves the new one, and the step can be undone, so it holds in both directions.

</details>
