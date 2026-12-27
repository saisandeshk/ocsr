---
name: dl-activation-elu
title: ELU, and the side that np.where computes in vain
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

ELU is ReLU with a soft left side: it bends down to a floor of $-\alpha$, so the mean of its outputs stays closer to 0. It has two formulas, one for each side, and `np.where` computes both of them for every element. For large inputs, the one that is not needed overflows.

**Forward.** `elu(x, alpha=1.0)` returns, element by element,

$$y = \begin{cases} x & x > 0 \\ \alpha\,(e^{x} - 1) & x \le 0 \end{cases}$$

**Backward.** `elu_backward(grad_output, x, alpha=1.0)` gets $\partial L / \partial y$ and the input $x$, and returns $\partial L / \partial x$. Find the slope of each side yourself.

### Example

On the left the output approaches the floor and the slope approaches 0.

```python
x = np.array([-10.0, -1.0, 0.5, 1000.0])
print(elu(x))
print(elu_backward(np.ones(4), x).round(4))
```

```text output
[-9.99954600e-01 -6.32120559e-01  5.00000000e-01  1.00000000e+03]
[0.     0.3679 1.     1.    ]
```

### Rules

- No overflow happens on the way, not even one whose result is thrown away. The tests turn such a warning into an error.
- Close to 0 on the left, $e^{x} - 1$ is almost $x$ itself: `elu(-1e-12)` keeps all its digits.
- At exactly 0 the slope is the one on the left, $\alpha$, as in PyTorch.
- `x` may have any shape, and nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: what is computed</summary>

In `np.where(x > 0, x, np.exp(x) - 1)`, all three arguments are finished arrays before `np.where` begins. Which elements of `x` go through `np.exp`?

</details>

<details>
<summary>Hint 2: a harmless number in its place</summary>

The left formula is only needed for `x` up to 0. For all other elements any number will do, as long as it does no harm. Which function replaces every positive number by 0?

</details>

<details>
<summary>Hint 3: the digits near 0</summary>

`np.exp(x) - 1` takes the difference of two numbers that are almost equal. `np.expm1(x)` computes the same without going through a number close to 1.

</details>

## Theory

### Why a value that nobody uses can ruin a gradient

In the forward pass the overflow only costs a warning, because `np.where` throws the `inf` away. In an autograd engine it comes back. The gradient that `where` sends to the side that was not chosen is 0. That side multiplies it by its own slope, and for $e^{1000}$ this is `inf`:

$$0 \cdot \infty = \text{nan}$$

It is then added to the correct gradient of the other side, and a sum with `nan` is `nan`. So `torch.where(x > 0, x, torch.exp(x) - 1)` returns correct values and wrong gradients for large `x`. The remedy is the one you use here: change the input of the side that is not needed, before the dangerous function sees it.

## Explanation

`np.minimum(x, 0)` leaves the elements on the left alone and turns the others into 0, so the exponential never sees a large number. What it returns for them is ignored by `np.where`.

The slope on the left is $\alpha\, e^{x}$. With the output it can also be written as $y + \alpha$, which saves the exponential. PyTorch uses that form when it has overwritten the input to save memory.

For $\alpha = 1$ both sides meet at 0 with the slope 1, and the function has no corner. For any other $\alpha$ it has one.

## Afterwards

<details>
<summary>Your values are right, but the gradient of `torch.where(x > 0, x, torch.exp(x) - 1)` is `nan` for `x = 1000`. Why?</summary>

Both sides are computed. The gradient sent to the unused side is 0, its slope is `inf`, and `0 * inf` is `nan`. Clamp the input of the exponential before it is used.

</details>

<details>
<summary>What does ELU do for very negative inputs?</summary>

It approaches $-\alpha$, and its slope approaches 0. So it is limited below, unlike Leaky ReLU.

</details>
