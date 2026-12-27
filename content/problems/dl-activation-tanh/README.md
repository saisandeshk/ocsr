---
name: dl-activation-tanh
title: Tanh that keeps its digits
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

Tanh goes from -1 to 1 and passes through 0, so it does not push the numbers of a network to one side as the sigmoid does. Recurrent networks use it for their state. NumPy has it ready. Written from exponentials, it shows two ways in which a correct formula gives wrong numbers.

**Forward.** `tanh_forward(x)` returns, element by element,

$$y = \tanh(x) = \frac{e^{x} - e^{-x}}{e^{x} + e^{-x}}$$

For large $x$ both exponentials leave the range of the type. For very small $x$ they are almost equal, and their difference loses its digits.

**Backward.** `tanh_backward(grad_output, output)` gets $\partial L / \partial y$ and the output $y$, and returns $\partial L / \partial x$. The slope can be written with the output alone:

$$\tanh'(x) = 1 - y^2$$

### Example

At 0 the slope is 1, four times that of the sigmoid.

```python
y = tanh_forward(np.array([-1.0, 0.0, 1.0]))
print(y)
print(tanh_backward(np.ones(3), y))
```

```text output
[-0.76159416  0.          0.76159416]
[0.41997434 1.         0.41997434]
```

### Rules

- Write the forward pass without `np.tanh`, `np.sinh` and `np.cosh`.
- `x` may be large: 1000 gives 1 and -1000 gives -1, without an overflow on the way.
- `x` may be tiny: near 0, $\tanh(x)$ is $x$ itself, so `1e-12` gives `1e-12` in all its digits.

### Hints

<details>
<summary>Hint 1: large numbers</summary>

Divide above and below by $e^{x}$. One kind of exponential is left. For which sign of $x$ is it harmless? For the other sign, remember that $\tanh(-x) = -\tanh(x)$.

</details>

<details>
<summary>Hint 2: tiny numbers</summary>

Print `np.exp(1e-12) - 1`. How many digits are right? The sum `1 + 1e-12` had to be rounded to 16 digits, and the subtraction took the first twelve of them away.

</details>

<details>
<summary>Hint 3: a function made for this</summary>

`np.expm1(z)` computes $e^{z} - 1$ without the detour over a number close to 1. Compute it once, for $z = -2|x|$. Both sides of the fraction can be written with it, and `np.copysign` puts the sign of `x` back.

</details>

## Theory

### Where the digits go

A `float64` has about 16 decimal digits. Take $x = 10^{-12}$. Then $e^{x} \approx 1.000000000001$, and only its last four digits say anything about $x$. When you subtract $e^{-x}$, the ones cancel, and those four digits are all that is left. No later step can bring the others back. The same happens wherever two nearly equal numbers are subtracted, and it is called cancellation.

### From sigmoid to tanh

With $\sigma(x) = 1 / (1 + e^{-x})$, the two are the same curve at another scale:

$$\tanh(x) = 2\,\sigma(2x) - 1$$

The outputs of tanh lie around 0 and those of the sigmoid around $1/2$. The factor 2 stands there twice, so the slope at 0 is $2 \cdot 2 \cdot \frac{1}{4} = 1$. The gradient still vanishes for large inputs, but it passes the middle undiminished.

## Explanation

With $a = |x|$ and everything divided by $e^{a}$, the fraction becomes

$$\tanh(a) = \frac{1 - e^{-2a}}{1 + e^{-2a}} = \frac{-m}{2 + m} \qquad m = e^{-2a} - 1$$

$m$ is what `np.expm1` computes. It lies between -1 and 0, so nothing overflows, and for tiny $a$ it is close to $-2a$ with all its digits.

$2\sigma(2x) - 1$ is tempting and right on paper. It subtracts 1 from a number close to 1, and for `1e-12` only about four digits survive. In the backward pass, $1 - y^2$ loses digits as well when $y$ is close to 1, but there the slope is close to 0, and a gradient that is almost 0 does not need them.

## Afterwards

<details>
<summary>How do you write the slope of tanh with its output $y$?</summary>

$1 - y^2$. It is 1 at $x = 0$ and goes to 0 on both sides.

</details>

<details>
<summary>What is cancellation?</summary>

Two nearly equal numbers are subtracted, their leading digits cancel, and what is left are the few last digits, with their rounding error. `np.exp(x) - 1` for tiny `x` is an example, and `np.expm1(x)` avoids it.

</details>

<details>
<summary>What does tanh have over the sigmoid in a hidden layer?</summary>

Its outputs lie around 0 and not around $1/2$, and its slope at 0 is 1 and not $1/4$, so gradients shrink less.

</details>
