---
name: support-vector-machines-sigmoid-kernel
title: A distance below zero (which similarities are kernels?)
tags: [svm, kernels, linear-algebra]
difficulty: Advanced
---

## Statement

A [kernel](support-vector-machines-polynomial-kernel) is a dot product in some larger space. Can one take any function that says how similar two points are? The *sigmoid kernel* stands in every library, and it looks harmless:

$$k(x, z) = \tanh(\gamma\, x \cdot z + c)$$

Put it to the test. If $K$ is the table of dot products between some points in *whatever* space, then the squared distance between two of them there is

$$d_{ij}^2 = K_{ii} + K_{jj} - 2 K_{ij}$$

because that is $\lVert a - b \rVert^2$ multiplied out. If this number is negative for a single pair, there is no such space. More generally, take any mix $\sum_i a_i\, p_i$ of the points. Its squared length is $a^\top K a$. So $K$ is a table of dot products exactly if $a^\top K a \ge 0$ for all $a$, which means: no eigenvalue is negative.

- `sigmoid_kernel(X, Z, gamma=1.0, coef0=0.0)` returns the table above for all pairs of rows, $(N, M)$. `X` is $(N, D)$ and `Z` is $(M, D)$.
- `squared_distances(K)` returns $d^2$ for all pairs, $(N, N)$, from a table $K$, $(N, N)$.
- `is_kernel(K)` returns `True` if no eigenvalue of the symmetric table $K$ is negative, and `False` otherwise.

### Example

The numbers 1 and 2. In the space of the sigmoid kernel, their squared distance would have to be below 0. The square of the product is a kernel, and the points are the numbers 1 and 4 there.

```python
X = np.array([[1.0], [2.0]])
for K in (sigmoid_kernel(X, X), (X @ X.T) ** 2):
    print(K.round(3).tolist(), is_kernel(K), squared_distances(K).round(3).tolist())
```

```text output
[[0.762, 0.964], [0.964, 0.999]] False [[0.0, -0.167], [-0.167, 0.0]]
[[1.0, 4.0], [4.0, 16.0]] True [[0.0, 9.0], [9.0, 0.0]]
```

### Rules

- A computer rounds, and an eigenvalue that should be 0 can come out as $-10^{-15}$. Count an eigenvalue as negative only if it is below $-10^{-10}$ times the largest absolute value of all eigenvalues.
- `is_kernel` returns a `bool` of Python.
- No loops. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the diagonal twice</summary>

`np.diag(K)` has the shape $(N,)$. You need it once as a column and once as a row, so that NumPy adds each entry to each other one.

</details>

<details>
<summary>Hint 2: symmetric tables</summary>

`np.linalg.eigvalsh` is made for symmetric matrices. It returns real numbers, in ascending order. `np.linalg.eigvals` may return complex ones because of rounding.

</details>

## Theory

### No negative eigenvalue is enough

If all eigenvalues are 0 or above, one can write down the points. Let $K = Q \Lambda Q^\top$ with the eigenvalues in $\Lambda$. Then the rows of $Q \Lambda^{1/2}$ are points whose dot products are $K$: multiply it by its own transpose, and $K$ comes out. With a negative eigenvalue, there is no root.

So for each finite set of points, the test decides exactly. For a function to be a kernel, *each* set of points has to pass it. That is Mercer's condition.

### How to build kernels without a test

If $k_1$ and $k_2$ are kernels, so are $k_1 + k_2$, any positive multiple, and $k_1 \cdot k_2$. The dot product is one, and so is every positive constant. From that follow all powers $(x \cdot z + c)^g$ with $c \ge 0$, and with an infinite sum also $e^{x \cdot z}$ and the [RBF kernel](support-vector-machines-rbf-kernel). A *difference* of two kernels need not be one. The series of $\tanh$ has negative terms, $t - \frac{t^3}{3} + \dots$, and there it breaks.

## Explanation

Why is the sigmoid kernel offered at all? It comes from the 1990s, when one hoped to get a neural network with one hidden layer in this way: each support vector would be a hidden unit. For some values of $\gamma$ and $c$, and data of a suitable size, the tables happen to have only tiny negative eigenvalues, and the machine works.

If they are not tiny, the theory of the support vector machine no longer holds. Its [dual problem](svm-dual-objective) then has no single peak, and the solver may stop anywhere. scikit-learn does not warn. If you use a similarity of your own, from edit distances of words for example, run a test like this one on a few hundred rows first.

One remedy is to add a constant to the diagonal of $K$. This raises every eigenvalue by this constant, until none is negative.

The tolerance in the rules has a reason. A table of 100 points in a plane has the rank 2, so 98 of its eigenvalues are 0, and about half of them come out slightly negative.

## Afterwards

<details>
<summary>How do you recognize on a table of similarities that it cannot consist of dot products?</summary>

It has a negative eigenvalue. Often one pair is enough: $K_{ii} + K_{jj} - 2K_{ij}$ would be a squared distance, and it is negative.

</details>

<details>
<summary>Which operations on two kernels give a kernel again?</summary>

The sum, the product, and multiplying by a positive number. The difference does not in general.

</details>

<details>
<summary>What do you do if your table has slightly negative eigenvalues?</summary>

Add a constant to the diagonal. It raises all eigenvalues by the same amount.

</details>
