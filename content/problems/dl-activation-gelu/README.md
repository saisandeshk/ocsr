---
name: dl-activation-gelu
title: GELU, a gate that opens smoothly
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

ReLU is a gate that is open or shut. GELU, the activation in BERT and GPT-2, opens it little by little: each input is multiplied by the probability that a normally distributed number is smaller than it.

**Forward.** `gelu_forward(x)` returns, element by element,

$$y = x \cdot \Phi(x) \qquad \Phi(x) = \frac{1}{2} \left( 1 + \operatorname{erf}\!\left( \frac{x}{\sqrt{2}} \right) \right)$$

**Backward.** `gelu_backward(grad_output, x)` gets $\partial L / \partial y$ and the input $x$, and returns $\partial L / \partial x$. You need the slope of $x \cdot \Phi(x)$. The slope of $\Phi$ is the bell curve:

$$\varphi(x) = \frac{1}{\sqrt{2\pi}}\, e^{-x^2 / 2}$$

Python has `math.erf` for a single number. `np.vectorize(math.erf, otypes=[float])` makes a function of it that takes arrays.

### Example

Far from 0, GELU looks like ReLU. Close to 0 it dips below the axis, and on the far side the slope is a little larger than 1.

```python
x = np.array([-3.0, -1.0, 0.0, 1.0, 3.0])
print(gelu_forward(x).round(4))
print(gelu_backward(np.ones(5), x).round(4))
```

```text output
[-0.004  -0.1587  0.      0.8413  2.996 ]
[-0.0119 -0.0833  0.5     1.0833  1.0119]
```

### Rules

- Use the exact form above, not the approximation with tanh.
- `x` may have any shape and any size, and nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a product</summary>

$x \cdot \Phi(x)$ is a product of two functions of $x$. Which rule gives the slope of a product? How many terms does it have?

</details>

<details>
<summary>Hint 2: check it at 0</summary>

At $x = 0$ one of the two terms disappears, and the other is $\Phi(0)$. Compare that with the slope in the example.

</details>

<details>
<summary>Hint 3: shared parts</summary>

Both functions need $\Phi$. Write it once, as a function of its own with the vectorized `erf`. The bell curve needs only `np.exp`.

</details>

## Theory

### Why it is not the output that is kept

For the sigmoid and tanh, the slope can be written with the output. Here it cannot. GELU falls from 0 to about -0.17 near $x = -0.75$ and rises again after that. So an output of -0.1 belongs to two inputs, one on the way down and one on the way up, and their slopes have opposite signs. The backward pass needs $x$ itself.

## Explanation

By the product rule, the slope is $1 \cdot \Phi(x) + x \cdot \varphi(x)$. Forgetting the second term is the usual mistake. At $x = 1$ the result is then 0.84 in place of 1.08, close enough that a network still learns, only worse.

For $x < -8$ or so, `1 + erf(...)` is exactly 0 in `float64`. The true value is smaller than $10^{-15}$, so nothing is lost here. Where such tails matter, $\frac{1}{2}\operatorname{erfc}(-x / \sqrt{2})$ keeps them.

`torch.nn.functional.gelu` computes this form. With `approximate="tanh"` it computes

$$\tfrac{1}{2}\, x \left( 1 + \tanh\!\left( \sqrt{2/\pi}\, (x + 0.044715\, x^3) \right) \right)$$

which GPT-2 was trained with, at a time when the exact form was slow on a GPU. Whoever loads weights of GPT-2 has to choose that one to get the same numbers.

## Afterwards

<details>
<summary>What does GELU multiply its input by?</summary>

By $\Phi(x)$, the probability that a normally distributed number is smaller than $x$: close to 0 far on the left, $1/2$ at 0, close to 1 far on the right.

</details>

<details>
<summary>What is the slope of $x \cdot \Phi(x)$?</summary>

$\Phi(x) + x\,\varphi(x)$, by the product rule, where $\varphi$ is the bell curve.

</details>

<details>
<summary>Why does the backward pass of GELU need the input, when that of the sigmoid is content with the output?</summary>

The sigmoid always rises, so each output belongs to one input and one slope. GELU falls and then rises, and the same output can come from two inputs with different slopes.

</details>
