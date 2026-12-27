---
name: math-definiteness-classification
title: Valley, peak or saddle?
tags: [math, linear-algebra, optimization]
difficulty: Intermediate
---

## Statement

Training has stopped moving: the gradient is 0. Is this the bottom of a valley? It can also be a peak, or a saddle like a mountain pass, which is the lowest point along the ridge and the highest point of the way across. The gradient cannot tell. The second derivatives can. Close to such a point, the loss changes by

$$\tfrac{1}{2}\, d^\top H d$$

for a small step $d$, where $H$ is the matrix of the second derivatives, the *Hessian*. The eigenvalues of $H$ are the curvatures along its eigenvectors.

Write two functions. `H` is $(N, N)$ and symmetric.

`kind_of_point(H, tolerance=1e-10)` returns one of four words:

| | |
| --- | --- |
| `"valley"` | all eigenvalues are above `tolerance` |
| `"peak"` | all are below `-tolerance` |
| `"saddle"` | one is above `tolerance`, and one is below `-tolerance` |
| `"unclear"` | everything else |

`way_down(H, tolerance=1e-10)` returns the direction in which the loss falls most steeply from there, or `None` if no eigenvalue is below `-tolerance`. It is an array $(N,)$ of length 1.

### Example

A pass: up along the first axis, down along the second. Then a valley, and a surface that is flat in one direction.

```python
mountain_pass = np.array([[2.0, 0.0], [0.0, -3.0]])
bowl = np.array([[2.0, 1.0], [1.0, 2.0]])
gutter = np.array([[2.0, 0.0], [0.0, 0.0]])
for H in (mountain_pass, bowl, gutter):
    print(kind_of_point(H), way_down(H))
```

```text output
saddle [0. 1.]
valley None
unclear None
```

### Rules

- `np.linalg.eigh` is allowed. It returns the eigenvalues in increasing order, and the vectors in the columns.
- A direction and its opposite are equally steep. Return the one whose entry with the largest absolute value is positive.
- If several directions are equally steep, any of them will do. The tests do not ask for this case.
- `H` is not changed.

### Hints

<details>
<summary>Hint 1: how many of each</summary>

Count the eigenvalues above the tolerance and those below its negative. Which counts belong to which word?

</details>

<details>
<summary>Hint 2: the steepest way</summary>

Along an eigenvector of length 1, the loss changes by half of its eigenvalue. Which one do you want? Where does its vector stand in the result of `eigh`?

</details>

## Theory

### Why eigenvalues are enough

The eigenvectors of a symmetric matrix stand at right angles and span the whole space. So every step is a mix $d = \sum_i t_i v_i$, and

$$d^\top H d = \sum_i \lambda_i\, t_i^2$$

There are no mixed terms left. If all $\lambda_i$ are positive, every step leads up. If one is negative, the step along its vector leads down, whatever the others say.

If one is 0 and none is negative, the second derivatives see a flat direction. $x^4$ has a valley at 0 and $x^3$ has none, and both have the second derivative 0 there. So the answer has to be "unclear".

### In many dimensions, saddles are the rule

Assume that each curvature is up or down by the toss of a coin. With 2 of them, half of the points with gradient 0 are saddles. With 100, a valley has a chance of $2^{-100}$. Real losses do not toss coins, but the picture is right: a network rarely sits in a bad valley, and often passes slowly by a saddle.

## Explanation

Looking at the signs on the diagonal is not enough. The matrix `[[1, 3], [3, 1]]` has ones there and is a saddle: along $(1, -1)$ it goes down.

The sign of the determinant shows a saddle only in two dimensions. With four, two curvatures down and two up give a positive one, and so do four up.

A step in the direction `way_down` leaves a saddle at once, while the gradient there is 0 and says nothing. In practice, the noise of [small batches](math-stochastic-gradient-descent) pushes the weights off a saddle, and nobody computes the direction. For a billion weights, $H$ cannot even be stored.

## Afterwards

<details>
<summary>The gradient is 0. What do the eigenvalues of the second derivatives say?</summary>

All positive: a valley. All negative: a peak. Both signs: a saddle. If some are 0 and the others have one sign, they do not decide it.

</details>

<details>
<summary>In which direction does one leave a saddle fastest?</summary>

Along the eigenvector with the most negative eigenvalue.

</details>

<details>
<summary>Is a matrix with positive numbers on its diagonal always a valley?</summary>

No. `[[1, 3], [3, 1]]` goes down along $(1, -1)$.

</details>
