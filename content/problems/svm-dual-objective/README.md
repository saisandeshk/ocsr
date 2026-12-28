---
name: svm-dual-objective
title: A budget for every row, traded two at a time (the SVM dual)
tags: [svm, optimization, kernels]
difficulty: Mastery
---

## Statement

A support vector machine can be described from two sides. From the first, one looks for the [weights of the widest street](support-vector-machines-margin-maximization). From the second, each training row $i$ gets a number $\alpha_i$: how hard it presses against the street. The rows press as hard as they can, that is, they maximize

$$W(\alpha) = \sum_i \alpha_i - \frac{1}{2} \sum_{i,j} \alpha_i \alpha_j\, y_i y_j\, K_{ij}$$

under two conditions: $0 \le \alpha_i \le C$ for each row, and $\sum_i \alpha_i y_i = 0$, so both sides press equally hard. $K_{ij}$ is the dot product of the rows $i$ and $j$, or a kernel. Both descriptions have the same solution, $w = \sum_i \alpha_i y_i x_i$.

The second condition forbids changing a single $\alpha$. So one changes *two* and holds all others fixed. For two, the best values have a formula. That is the method SMO, *sequential minimal optimization*, which works inside `SVC` to this day.

With $f = K (\alpha y)$, the scores without the constant, the step for the pair $(i, j)$ is:

1. $\eta = K_{ii} + K_{jj} - 2K_{ij}$. If $\eta \le 10^{-12}$, change nothing.
2. The best $\alpha_j$ would be $\alpha_j + \dfrac{y_j \left( (f_i - y_i) - (f_j - y_j) \right)}{\eta}$.
3. Clip it to the range in which *both* numbers stay between 0 and $C$. If $y_i = y_j$, their sum $s = \alpha_i + \alpha_j$ is fixed, and the range is from $\max(0, s - C)$ to $\min(C, s)$. If not, their difference $d = \alpha_j - \alpha_i$ is fixed, and it is from $\max(0, d)$ to $\min(C, C + d)$.
4. $\alpha_i$ follows from the fixed sum or difference.

Write three functions. `alpha` and `y` are $(N,)$, `y` holds $-1$ and $1$, and `K` is $(N, N)$.

- `dual_objective(alpha, y, K)` returns $W$ as a `float`.
- `improve_pair(alpha, y, K, C, i, j)` returns a new array with the step above done for $i \ne j$.
- `smo(y, K, C, sweeps)` begins with zeros and goes `sweeps` times through all pairs $i < j$, in the order $(0, 1), (0, 2), \dots, (1, 2), \dots$ It returns $\alpha$.

### Example

Six points. In the end, only the three that touch the street press. The others have the number 0. From the numbers one gets the weights.

```python
X = np.array([[1, 1], [2, 0.5], [0, 3], [4, 3], [5, 4.5], [3, 5]])
y = np.array([-1, -1, -1, 1, 1, 1])
K = X @ X.T
for sweeps in (1, 5, 100):
    alpha = smo(y, K, C=10.0, sweeps=sweeps)
    print(sweeps, alpha.round(3), round(dual_objective(alpha, y, K), 4))
w = (alpha * y) @ X
print(w.round(3), "width", round(2 / np.linalg.norm(w), 2))
```

```text output
1 [0.154 0.03  0.    0.184 0.    0.   ] 0.1585
5 [0.    0.16  0.045 0.205 0.    0.   ] 0.205
100 [0.    0.16  0.045 0.205 0.    0.   ] 0.205
[0.5 0.4] width 3.12
```

### Rules

- `K` is symmetric without negative eigenvalues.
- `improve_pair` leaves the array that it gets as it is.
- Compute $f$ anew for each step. It is not the fastest way, but there is nothing that can get out of date.

### Hints

<details>
<summary>Hint 1: the objective without loops</summary>

Put $\alpha_i y_i$ into one vector $v$. The double sum is $v^\top K v$.

</details>

<details>
<summary>Hint 2: what the other one does</summary>

Let $\alpha_j$ change by $\delta$. For $\sum \alpha_i y_i$ to stay, $\alpha_i$ has to change by $-y_i y_j\, \delta$. This holds in both cases.

</details>

<details>
<summary>Hint 3: how far may it go</summary>

`np.clip(value, low, high)`, with `low` and `high` from point 3. Compute them from the old values.

</details>

## Theory

### Where the step comes from

Change $\alpha_j$ by $\delta$ and $\alpha_i$ by $-y_i y_j \delta$. Put this into $W$ and sort by powers of $\delta$:

$$W(\delta) = W(0) + \delta\, y_j \left( (f_i - y_i) - (f_j - y_j) \right) - \frac{1}{2} \eta\, \delta^2$$

That is a parabola, open to the bottom, with its peak at the $\delta$ of step 2. $\eta$ is the squared distance of the two points in the space of the kernel, and so it is never negative. If the peak lies outside of the range, the best allowed place is the end that is closest to it, since a parabola falls on both sides.

### Why most numbers are 0

At the solution, each row is in one of three states. It lies outside of the street and has $\alpha_i = 0$. It lies exactly at the edge, with $0 < \alpha_i < C$. Or it stands inside the street or on the wrong side, and presses with all it may, $\alpha_i = C$. Rows of the first kind do not appear in $w$ at all.

## Explanation

$C$ is a budget. Without it, a single row on the wrong side would press harder and harder, and there would be no solution. With it, the row gives up at $C$. So a small $C$ allows a wide street with rows in it, and a large one insists.

The data appear in `K` only. Whoever wants a curved border [changes the kernel](support-vector-machines-kernel-pegasos), and not one line of this program.

The constant $b$ is missing in all formulas because it cancels in the difference of two rows. Afterwards one gets it from any row at the edge: there, $w \cdot x_i + b = y_i$.

Real programs do not go through all pairs. They pick the pair that violates the conditions most, keep $f$ up to date, and stop when no violation is above a tolerance. For $N$ rows, the time grows between $N^2$ and $N^3$. That is the reason why `SVC` is slow from some ten thousand rows on, and `LinearSVC` is not.

## Afterwards

<details>
<summary>Why does SMO change two numbers at a time and not one?</summary>

$\sum_i \alpha_i y_i$ has to stay 0. A single change would violate it.

</details>

<details>
<summary>What does it mean if $\alpha_i$ is 0, between 0 and C, or equal to C?</summary>

The row lies outside of the street, exactly at its edge, or inside of it or on the wrong side.

</details>

<details>
<summary>How do you get the weights from the $\alpha$?</summary>

$w = \sum_i \alpha_i y_i x_i$. Only the support vectors appear in the sum.

</details>
