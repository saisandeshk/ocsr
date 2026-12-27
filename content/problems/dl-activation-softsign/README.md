---
name: dl-activation-softsign
title: "Softsign: a slope that fades slowly"
tags: [deep-learning, activations]
difficulty: Beginner
---

## Statement

Softsign maps every number to one between -1 and 1, like tanh, and needs no exponential for it. The difference shows far from 0. The slope of tanh falls off exponentially there, and that of softsign only with the square of the distance, so a unit that has gone too far still learns something.

**Forward.** `softsign(x)` returns, element by element,

$$y = \frac{x}{1 + |x|}$$

**Backward.** `softsign_backward(grad_output, output)` gets $\partial L / \partial y$ and the output $y$ of the forward pass, and returns $\partial L / \partial x$. It never sees `x`. Work out the slope, and then write it with $y$ alone.

Everything has the shape of `x`, which may be any.

### Example

At 9, nine tenths of the way are done, and the slope is one hundredth. That of tanh would be 0.00000006.

```python
y = softsign(np.array([-1.0, 0.0, 3.0, 9.0]))
print(y)
print(softsign_backward(np.ones(4), y))
```

```text output
[-0.5   0.    0.75  0.9 ]
[0.25   1.     0.0625 0.01  ]
```

### Rules

- The slope at 0 is 1.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one side first</summary>

For $x > 0$ the function is $x / (1 + x)$. What is its derivative by the quotient rule? What changes for $x < 0$?

</details>

<details>
<summary>Hint 2: away from x</summary>

The slope contains $1 / (1 + |x|)$. Compute $1 - |y|$ and compare.

</details>

<details>
<summary>Hint 3: the backward pass</summary>

It has the same form as the one for the sigmoid: the gradient that comes in, times a slope made from the output.

</details>

## Theory

### The slope, from the output

For $x \ge 0$, the quotient rule gives

$$y' = \frac{(1 + x) - x}{(1 + x)^2} = \frac{1}{(1 + x)^2}$$

The function is odd, $y(-x) = -y(x)$, so its slope is the same on both sides: $y' = 1 / (1 + |x|)^2$. And since

$$1 - |y| = 1 - \frac{|x|}{1 + |x|} = \frac{1}{1 + |x|}$$

the slope is $(1 - |y|)^2$.

### How slowly it fades

| $x$ | slope of tanh | slope of softsign |
| --- | --- | --- |
| 1 | 0.42 | 0.25 |
| 3 | 0.0099 | 0.063 |
| 10 | 0.0000000082 | 0.0083 |

Near 0 tanh passes more. From about 2 on it is the other way round, and at 10 the factor between them is a million.

## Explanation

The absolute value has a corner at 0, but the function does not: the slope comes to 1 from both sides. So 0 needs no special case.

`output` is all that the backward pass needs, as with [the sigmoid](dl-activation-sigmoid) and [tanh](dl-activation-tanh). The layer can forget its input, which saves memory in training.

A long tail has a price. To get from 0.9 to 0.99, softsign needs an input of 99 in place of 9. Tanh gets there at 2.6. In practice softsign is rare. PyTorch has it as `torch.nn.Softsign`.

## Afterwards

<details>
<summary>Tanh and softsign both end at 1. Why does a unit far from 0 learn faster with softsign?</summary>

Its slope falls like $1/x^2$, and that of tanh like $4e^{-2x}$. At 10 these are about $10^{-2}$ and $10^{-8}$, and the gradient is multiplied by them.

</details>

<details>
<summary>Why is it useful to write a slope with the output rather than the input?</summary>

The backward pass then needs only the output, which the next layer keeps anyway. The input does not have to be stored.

</details>
