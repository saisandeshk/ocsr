---
name: autodiff-double-backward
title: The gradient of a gradient (double backward, Newton without a matrix)
tags: [autograd, calculus, optimization]
difficulty: Mastery
---

## Statement

The backward pass computes numbers. If it computed *expressions* instead, made of the same operations as the forward pass, one could differentiate them again, as often as one likes. With that you get the curvature of a function exactly. One needs it for steps that know how far to go, for penalties on the size of a gradient, and for networks that solve differential equations.

A `Var` is a number that knows what it was made from: `node.op` is one of `"+"`, `"*"`, `"**"`, `"exp"`, `"log"`, `"sin"`, `"cos"` or `None`, `node.inputs` is the tuple of the `Var`s it was made from, and `node.value` is a `float`. For `"**"`, the exponent `node.power` is an integer and no `Var`. Everything else, like `-` and `/`, is made of these.

Write four functions.

- `pull_back(node, g)`: the output of a program changes by the `Var` `g` per unit of `node`. Return a list with one `Var` for each input: how much the output changes per unit of this input, through this node. The results are made with operations on `Var`s, so that they can be differentiated.
- `grad(output, inputs)` returns the list of the derivatives of `output` with respect to each `Var` in the list `inputs`, again as `Var`s. It goes through the graph once.
- `hessian_times(f, x, v)` returns the product of the matrix of the second derivatives of `f` at the point `x` with `v`, as a list of floats. `x` and `v` are lists of $n$ floats, and `f` takes $n$ `Var`s and returns one. The matrix itself never appears.
- `newton(f, x, steps)` returns the point after that many steps $x \leftarrow x - H^{-1} \nabla f(x)$, as a list of floats. The given function `solve(times, b)` finds the $d$ with $H d = b$, and all that it wants to know about $H$ is the function `times(v)`, which returns $H v$.

### Example

Three derivatives of $x^3$ at 2. Then a function with a long, curved valley and its lowest point at $(1, 1)$. Newton's method is there after six steps. Gradient descent is still on its way after 10,000.

```python
x = Var(2.0)
first = grad(x**3, [x])[0]
second = grad(first, [x])[0]
print(first.value, second.value, grad(second, [x])[0].value)

def valley(x, y):
    return (1 - x) ** 2 + 100 * (y - x**2) ** 2

for steps in range(7):
    a, b = newton(valley, [-1.2, 1.0], steps)
    print(steps, f"{valley(Var(a), Var(b)).value:.1e}")

a, b = -1.2, 1.0
for _ in range(10_000):
    p, q = Var(a), Var(b)
    da, db = grad(valley(p, q), [p, q])
    a, b = a - 0.001 * da.value, b - 0.001 * db.value
print(f"{valley(Var(a), Var(b)).value:.1e}")
```

```text output
12.0 12.0 6.0
0 2.4e+01
1 4.7e+00
2 1.4e+03
3 5.6e-02
4 3.1e-01
5 1.9e-11
6 3.4e-20
5.9e-05
```

### Rules

- An input that `output` does not depend on has the derivative 0. If an input is `output` itself, its derivative is 1. Inputs can also be nodes in the middle of the graph.
- $x^0$ is 1 everywhere, and its derivative is 0, also at $x = 0$. The second derivative of $x^2$ at 0 has to come out as 2.
- `grad` calls `pull_back` once for each node. A node can be used many times, and then there may be billions of ways from the output to an input.
- A graph can be a chain of 10,000 nodes, so there is no recursion.
- One call of `hessian_times` makes at most 60 times as many `Var`s as one call of `f`, whatever $n$ is.
- No function changes a node that exists already.

### Hints

<details>
<summary>Hint 1: what does the product rule say about one factor?</summary>

For `z = x * y` the input `x` receives `g` times `y`. Write it with the `Var` `y` and not with `y.value`. What would be lost with the number?

</details>

<details>
<summary>Hint 2: in which order?</summary>

A node may only hand on its derivative when it has received all parts of it. So every node has to come after all nodes that use it. Collect the nodes with a stack such that inputs come first, and go through this list from its end.

</details>

<details>
<summary>Hint 3: a matrix times a vector, from one more gradient</summary>

The entry $i$ of $Hv$ is $\sum_j \frac{\partial^2 f}{\partial x_i \partial x_j} v_j$. Take $\frac{\partial}{\partial x_i}$ out of the sum. Of which single number is this the derivative?

</details>

## Theory

### Why the matrix is not needed

The vector $v$ does not depend on $x$, so

$$(Hv)_i = \sum_j \frac{\partial}{\partial x_i}\left(\frac{\partial f}{\partial x_j}\right) v_j = \frac{\partial}{\partial x_i}\left(\nabla f \cdot v\right)$$

The right side is the derivative of one number, and reverse mode gives the derivatives of one number with respect to all inputs in one sweep. Each operation makes a small, fixed number of new ones in the sweep. So the gradient costs a constant times as much as the function, and the gradient of $\nabla f \cdot v$ a constant times as much as that. The number of inputs does not appear. The full matrix would take $n$ of these products.

### Why a step of Newton goes far

Near a point, $f$ looks like $f(x) + \nabla f \cdot d + \frac{1}{2} d^\top H d$. The derivative of this with respect to $d$ is $\nabla f + H d$, and it is 0 for $d = -H^{-1} \nabla f$. If $f$ is a quadratic function, one step is enough. Otherwise the error of the model shrinks with the square of the distance, so near the goal each step doubles the number of correct digits.

## Explanation

The whole difference to an ordinary backward pass is the type of what flows back. With floats the graph ends there. With `Var`s the backward pass leaves a graph of its own. PyTorch does the same if you say `create_graph=True`, and it is off by default, because this graph takes memory. JAX turns functions into functions, so there you write `grad(grad(f))`.

Look at the numbers of the example again. After the second step the function is higher than at the start. The model fits near the point, and the step went out of the region where it fits. That is why real programs do not take the full step blindly: they check whether the function went down, and shorten the step otherwise. If the curvature is negative in some direction, the step even leads to a saddle or a maximum.

For a large network one takes the products $Hv$ by *forward over reverse*: the backward pass runs with numbers that carry a small change along. It gives the same result and does not have to keep a second graph.

A frequent mistake is to write the derivative of `exp` as `g * node.value`. The first derivative is right, and the second is 0 where it should not be.

## Afterwards

<details>
<summary>What has to be true of a backward pass that can be differentiated again?</summary>

It has to be made of operations that are recorded, like the forward pass. If it uses the stored numbers instead of the nodes, the second derivative loses all parts that go through them.

</details>

<details>
<summary>What does the product of the Hessian with a vector cost?</summary>

A small multiple of the function itself, whatever the number of inputs. It is the gradient of the single number ∇f · v.

</details>

<details>
<summary>What does Newton's method do in one step?</summary>

It goes to the point where the slope of the local quadratic model is 0. That is the lowest point only if the curvature is positive in all directions.

</details>
