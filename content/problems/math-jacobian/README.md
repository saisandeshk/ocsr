---
name: math-jacobian
title: One matrix that says how a network reacts
tags: [math, calculus, jacobian, backpropagation]
difficulty: Advanced
---

## Statement

A layer takes a vector and returns a vector. How does each output react to each input? The answer is a matrix, the *Jacobian*:

$$J_{ij} = \frac{\partial y_i}{\partial x_j}, \qquad y(x + h) \approx y(x) + J h$$

There is a row for each output and a column for each input. Close to $x$, the layer does what this matrix does. So if two layers follow each other, their Jacobians are multiplied, and this is all that backpropagation is made of.

Here each layer computes $y = \tanh(W x + b)$, entry by entry. The derivative of $\tanh(z)$ is $1 - \tanh^2(z)$.

Write two functions. Both return a pair: the output, and its Jacobian with respect to the *input*.

`layer(W, b, x)`: `W` is $(M, N)$, `b` is $(M,)$, `x` is $(N,)$. Return $y$, $(M,)$, and $J$, $(M, N)$.

`network(layers, x)`: `layers` is a list of pairs `(W, b)`, the first layer first. Return the output of the last layer, $(K,)$, and its Jacobian with respect to `x`, $(K, N)$.

### Example

A network with 2 inputs, 3 hidden numbers and 1 output. Its Jacobian has one row and two columns. It predicts what a small change of the input does.

```python
first = np.array([[1.0, -1.0], [0.5, 0.5], [0.0, 2.0]]), np.zeros(3)
second = np.array([[1.0, 2.0, -1.0]]), np.array([0.1])
x, h = np.array([0.3, -0.2]), np.array([0.01, 0.02])
y, J = network([first, second], x)
print(J.round(4))
print((J @ h).round(4), (network([first, second], x + h)[0] - y).round(4))
```

```text output
[[ 0.7023 -0.5906]]
[-0.0048] [-0.0051]
```

### Rules

- Compute the Jacobian exactly, without differences.
- An empty list of layers returns `x` itself and the unit matrix.
- `x` may hold whole numbers. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one layer</summary>

$y_i = \tanh(z_i)$ with $z_i = \sum_j w_{ij} x_j + b_i$. By the chain rule, what is $\partial y_i / \partial x_j$? One factor depends only on $i$. How does one multiply each row of a matrix with its own number?

</details>

<details>
<summary>Hint 2: several layers</summary>

The change $h$ goes through the first matrix, then through the second. In which order do they stand in the product? And at which point does each layer need its Jacobian?

</details>

## Theory

### The chain rule is a matrix product

Let $u = g(x)$ and $y = f(u)$. A small change $h$ of $x$ changes $u$ by $J_g h$. This is a small change of $u$, so $y$ changes by

$$J_f\, (J_g\, h) = (J_f J_g)\, h$$

Written out for one entry:

$$\frac{\partial y_i}{\partial x_j} = \sum_k \frac{\partial y_i}{\partial u_k}\, \frac{\partial u_k}{\partial x_j}$$

The input $x_j$ reaches $y_i$ by all the $u_k$, and the effects along all ways add up.

$J_f$ has to be taken at $u = g(x)$, the point at which $f$ really works, and not at $x$. That is why one has to run forward through the network before one can go back.

## Explanation

For a loss, the last Jacobian has a single row. Then it pays to multiply from the left: a row times a matrix gives a row again, and no two large matrices ever meet. From the right, one would carry a full matrix along. That is [the question of the brackets](numpy-matrix-multiplication), and backpropagation is the answer: start at the end, and carry one row through all layers.

So no framework builds the $J$ of a layer. Each operation only knows how to multiply a row with it. If one needs the full matrix, `torch.func.jacrev` builds it row by row and `torch.func.jacfwd` column by column.

The slope of tanh is at most 1, and near 0 for large $z$. With many layers, the product gets smaller and smaller. This is how [gradients vanish](dl-training-vanishing-exploding-gradients).

The order of the axes is a matter of agreement. Some books write the transposed matrix. With the outputs in the rows, $Jh$ is a plain matrix times vector, and the chain rule has the order of $f(g(x))$.

## Afterwards

<details>
<summary>What stands in row $i$ and column $j$ of a Jacobian?</summary>

How much output $i$ changes per unit of input $j$.

</details>

<details>
<summary>What is the Jacobian of $f(g(x))$?</summary>

$J_f J_g$, with $J_f$ taken at the point $g(x)$.

</details>

<details>
<summary>Why does backpropagation begin at the loss?</summary>

The loss is one number, so its Jacobian is one row. A row times a matrix is cheap and stays a row, through all layers.

</details>
