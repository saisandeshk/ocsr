---
name: support-vector-machines-kernel-pegasos
title: A curved border from a straight method (kernel SVM)
tags: [svm, kernels, classification]
difficulty: Advanced
---

## Statement

A heap of points, and a ring of others around it. No straight line separates them. A support vector machine with a [kernel](support-vector-machines-polynomial-kernel) does it, and its training loop fits on half a page. The method is called *Pegasos*.

The machine never stores weights. It keeps one count $a_i$ for each training row, which says how often this row was in trouble. The score of any point $x$ after $t$ steps is

$$f(x) = \frac{1}{\lambda t} \sum_{j=1}^{N} a_j\, y_j\, k(x_j, x)$$

In step $t = 1, 2, 3, \dots$ the machine looks at one training row $i$ and computes its score with the counts so far. If $y_i f(x_i) < 1$, the row is on the wrong side or too close to the border, and $a_i$ goes up by 1. That is all.

- `kernel_pegasos(K, y, lam, iterations)` returns the counts, $(N,)$. `K` is the table $k(x_i, x_j)$ of the training rows, $(N, N)$, and `y` is $(N,)$ with $-1$ and $1$. The steps go through the rows in their order, and begin again after the last one.
- `scores(K_new, a, y, lam, iterations)` returns $f$ for new points, $(M,)$, with $t$ = `iterations`. `K_new` is $(M, N)$: the kernel of each new point with each training row.

### Example

A heap and a ring. With the plain dot product as the kernel, the machine is lost. With the RBF kernel it is right everywhere, and only some of the 200 rows were ever in trouble.

```python
rng = np.random.default_rng(0)
y = np.tile([1, -1], 100)
angle = rng.uniform(0, 2 * np.pi, 200)
radius = np.where(y == 1, 1.0, 3.0) + 0.3 * rng.normal(size=200)
X = radius[:, None] * np.column_stack([np.cos(angle), np.sin(angle)])
rbf = np.exp(-((X[:, None] - X) ** 2).sum(axis=2))
for K in (X @ X.T, rbf):
    a = kernel_pegasos(K, y, lam=0.01, iterations=2000)
    right = np.sign(scores(K, a, y, 0.01, 2000)) == y
    print(right.mean(), np.count_nonzero(a))
```

```text output
0.465 193
1.0 93
```

### Rules

- In step $t$, the score is divided by $\lambda t$, also in the first step, when all counts are 0.
- A row with $y_i f(x_i) = 1$ exactly is not counted up.
- The counts are floats. With 0 iterations, `kernel_pegasos` returns zeros.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which row is it?</summary>

Step $t$ begins at 1, and rows at 0. With 5 rows, the step 6 looks at row 0 again.

</details>

<details>
<summary>Hint 2: the score of a training row</summary>

$\sum_j a_j y_j K_{ij}$ is the dot product of `a * y` with one row of `K`.

</details>

## Theory

### Where the counts come from

Write the machine with weights in the large space, with the loss $\frac{\lambda}{2} \lVert w \rVert^2 + \max(0,\, 1 - y\, w \cdot \phi(x))$ for one row. One step of gradient descent with the learning rate $\frac{1}{\lambda t}$ does

$$w \leftarrow \left(1 - \frac{1}{t}\right) w + \frac{1}{\lambda t}\, y_i\, \phi(x_i) \quad \text{if } y_i\, w \cdot \phi(x_i) < 1$$

and only the shrinking otherwise. Follow what was added in step $s$, $\frac{1}{\lambda s} y_i \phi(x_i)$. All later steps shrink it by $\frac{s}{s+1} \cdot \frac{s+1}{s+2} \cdots \frac{t-1}{t} = \frac{s}{t}$. So after step $t$, it is $\frac{1}{\lambda t} y_i \phi(x_i)$, whichever step it came from.

All additions have the same factor, and one needs to remember only *how many* there were for each row. That is $a_i$. The odd learning rate was chosen for this.

### Why the kernel fits in

$w$ is a mix of the rows $\phi(x_j)$, so its dot product with $\phi(x)$ is a mix of kernels. No $\phi$ is ever computed.

## Explanation

The rows with $a_i = 0$ were never in trouble. They can be thrown away after the training, and the scores stay the same. The others are the support vectors. How many there are decides how fast the machine is in use, because each new point has to be compared with all of them.

$\lambda$ plays the part of $1 / (C N)$ in scikit-learn. A larger $\lambda$ gives a smoother border and more rows in trouble.

The machine has no constant $b$. With the RBF kernel it is not missed. With the plain dot product it is: without it, each border goes through the origin. That is one of two reasons for the poor first line in the example. The other one is that no line would do.

`SVC` finds the exact optimum with the method of the [next page](svm-dual-objective). Pegasos comes close to it, and stops when you tell it to. The original looks at rows drawn at random. Here they come in turn, so that the result can be compared.

## Afterwards

<details>
<summary>What does a kernel machine remember instead of weights?</summary>

One number for each training row, and those rows for which it is not 0. The score of a new point is a sum over them.

</details>

<details>
<summary>Why is Pegasos content with counting how often each row was in trouble?</summary>

The learning rate $1/(\lambda t)$ and the shrinking work together such that each addition has the same factor in the end, whichever step it came from.

</details>

<details>
<summary>What decides how fast a trained kernel machine answers?</summary>

The number of its support vectors. Each new point is compared with all of them.

</details>
