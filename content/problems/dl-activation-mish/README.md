---
name: dl-activation-mish
title: "Mish: backward through one step at a time"
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

Mish is built from three known functions, and the slope of the whole is a formula that nobody wants to learn by heart. Autograd never writes it down. It goes back through one step at a time, and each step knows only its own rule. Do the same by hand.

**Forward.** `mish_forward(x)` returns, element by element,

$$y = x \cdot \tanh(\operatorname{softplus}(x)) \qquad \operatorname{softplus}(x) = \log(1 + e^{x})$$

In steps, with names for what lies in between:

```text
a = softplus(x)
t = tanh(a)
y = x * t
```

**Backward.** `mish_backward(grad_output, x)` gets $\partial L / \partial y$ and the input $x$. It goes through the three steps from the last to the first, and returns $\partial L / \partial x$.

The starter brings `softplus(x)` and `sigmoid_forward(x)` along, both safe for large inputs. The slope of softplus is the sigmoid, and the slope of tanh is $1 - t^2$.

### Example

Like SiLU, Mish dips below 0 on the left and approaches `x` on the right.

```python
x = np.array([-1.0, 0.0, 1.0])
print(mish_forward(x).round(4))
print(mish_backward(np.ones(3), x).round(4))
```

```text output
[-0.3034  0.      0.8651]
[0.0592 0.6    1.049 ]
```

### Rules

- `x` may have any shape and any size. Large inputs do not overflow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the last step first</summary>

`y = x * t` has two inputs. Write down the gradient for each of them, and give the one for `t` a name of its own.

</details>

<details>
<summary>Hint 2: two more steps</summary>

From the gradient for `t` you get the one for `a`, by the slope of tanh. From the gradient for `a` you get one for `x`, by the slope of softplus. Each is a single multiplication.

</details>

<details>
<summary>Hint 3: x stands there twice</summary>

`x` goes into the first step and into the last. So two gradients arrive at it, one from each. What do you do with them?

</details>

## Theory

### From steps to a formula

Go back with $g = \partial L / \partial y$:

$$\frac{\partial L}{\partial t} = g\, x \qquad \frac{\partial L}{\partial a} = \frac{\partial L}{\partial t}\, (1 - t^2) \qquad \frac{\partial L}{\partial x} = \frac{\partial L}{\partial a}\, \sigma(x) + g\, t$$

Put together, the slope is $t + x\,(1 - t^2)\,\sigma(x)$. You get the formula for free, but you do not need it. With three steps, that is a convenience. In a network with a hundred of them, going step by step is the only way that stays manageable, and it also computes each part only once.

## Explanation

The backward pass has one line for each step of the forward pass, in the opposite order, and the names say what each gradient belongs to. Code like this can be checked line by line against the forward pass, which a formula in one line cannot.

`log(1 + exp(x))` written out would overflow for large `x`. The `softplus` that comes along avoids that, and you write it yourself in [a later problem](dl-activation-softplus).

PyTorch has Mish as `torch.nn.functional.mish`. It was used in the object detector YOLOv4.

## Afterwards

<details>
<summary>In which order does a backward pass go through the steps, and what does each step need?</summary>

From the last to the first. Each step needs the gradient for its output, its own rule, and the values that rule asks for from the forward pass.

</details>

<details>
<summary>What is the slope of $\log(1 + e^{x})$?</summary>

$e^{x} / (1 + e^{x})$, the sigmoid of $x$.

</details>
