---
name: dl-core-numerical-gradient-checking
title: Is this gradient right?
tags: [deep-learning, autograd, debugging]
difficulty: Intermediate
---

## Statement

A wrong gradient does not crash. The network trains anyway, a little worse, and nobody knows why. So whoever writes a backward pass by hand measures it: move one input a tiny step up and a tiny step down, look how much the loss changes, and compare that with what the formula says.

$$\frac{\partial f}{\partial x_i} \approx \frac{f(x + \varepsilon e_i) - f(x - \varepsilon e_i)}{2 \varepsilon}$$

$e_i$ is 1 at place $i$ and 0 everywhere else, so only one element moves at a time.

Write three functions.

- `numerical_gradient(f, x, eps=1e-5)` measures the slope for every element of `x`, a number or an array. `f` takes something of the shape of `x` and returns a number. The result has the shape of `x`.
- `relative_error(analytical, numerical)` says how far apart two gradients $a$ and $n$ are, compared with their size: $\dfrac{\lVert a - n \rVert}{\max(\lVert a \rVert, \lVert n \rVert, 10^{-12})}$. For numbers, $\lVert \cdot \rVert$ is the absolute value. For arrays it is the root of the sum of all squares.
- `gradient_check(f, x, analytical_grad, eps=1e-5, tolerance=1e-5)` puts them together. It returns `True` when the error is below the tolerance and `False` when not.

### Example

The sum of the squares has the gradient $2x$. Whoever forgets the 2 is found out.

```python
f = lambda x: (x**2).sum()
x = np.array([1.0, -2.0, 3.0])
print(numerical_gradient(f, x).round(6))
print(gradient_check(f, x, 2 * x), gradient_check(f, x, x))
```

```text output
[ 2. -4.  6.]
True False
```

### Rules

- `x` is as it was when the function returns, also if it holds whole numbers.
- Two gradients of 0 are equal: their error is 0 and not `nan`.
- `gradient_check` returns a `bool`.

### Hints

<details>
<summary>Hint 1: one element after the other</summary>

`np.ndindex(x.shape)` goes through all places of an array of any shape, also through the single place of a number, whose shape is `()`.

</details>

<details>
<summary>Hint 2: whole numbers</summary>

What does `x[i] += 1e-5` do to an array of whole numbers? And whose array would it be?

</details>

<details>
<summary>Hint 3: one formula for both</summary>

For a number, the root of the sum of all squares is its absolute value. So one line serves both cases.

</details>

## Theory

### Why two sides, and how small a step

$f(x + \varepsilon) = f(x) + \varepsilon f'(x) + \tfrac{\varepsilon^2}{2} f''(x) + \dots$, and for $x - \varepsilon$ the second term has a minus while the third keeps its plus. In the difference the third one cancels. What is left is an error of the order $\varepsilon^2$. With one side only, $(f(x + \varepsilon) - f(x)) / \varepsilon$, it is of the order $\varepsilon$.

So the step should be small. But if it is too small, `f` gives two numbers that agree in nearly all of their 16 digits, and their difference consists of rounding errors. These are the errors for $e^x$ at 1:

```text
step     two sides   one side
1e-01      5e-03       1e-01
1e-03      5e-07       1e-03
1e-05      6e-11       1e-05
1e-07      6e-11       1e-07
1e-09      7e-09       2e-07
1e-11      1e-05       3e-05
```

A step near $10^{-5}$ or $10^{-6}$ is the best one can do with 64 bits.

### Why relative

A difference of 0.001 is nothing between two gradients of 1,000, and a clear mistake between two gradients of 0.001. Dividing by the size makes one tolerance fit both.

## Explanation

The solution works on a copy with floats. An array of whole numbers would round `x + 1e-5` back to `x`, and every slope would be 0. Because each element is put back before the next one moves, only one of them is ever off its place.

`f` runs twice for every element. For a layer with a million weights that is two million forward passes, while the backward pass gives all slopes at once for the price of about two. That is why networks are trained with backpropagation, and why the measured gradient is only for checking it, on a few small arrays.

Know what it cannot check. At the kink of a ReLU, one side has the slope 0 and the other 1, so the two sides measure 0.5. Dropout draws a new mask with every call, unless you fix the seed inside `f`. And with 32 bits the best step is near $10^{-2}$ or $10^{-3}$, and an error of $10^{-3}$ is normal. PyTorch has all of this as `torch.autograd.gradcheck`, which asks for 64 bits.

## Afterwards

<details>
<summary>Why is $\varepsilon = 10^{-12}$ a worse step than $10^{-5}$?</summary>

The two values of `f` then agree in nearly all of their digits. Their difference is made of rounding errors, and dividing by the tiny step makes these large.

</details>

<details>
<summary>Why does one not train networks with measured gradients?</summary>

Each weight needs two forward passes of its own. The backward pass gives the gradients of all weights together for about the price of two.

</details>

<details>
<summary>A gradient check fails for a network with dropout, though its backward pass is right. Why?</summary>

The two forward passes used different masks, so their difference is not only the effect of the small step. Fix the seed, or turn dropout off.

</details>
