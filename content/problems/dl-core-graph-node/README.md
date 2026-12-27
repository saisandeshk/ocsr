---
name: dl-core-graph-node
title: A number that knows how it was made
tags: [deep-learning, autograd]
difficulty: Intermediate
---

## Statement

You have the rules for [a sum](dl-core-backward-addition) and for [a product](dl-core-backward-multiplication). What is missing is somebody who applies them. While the numbers are computed, a library for deep learning writes down which operation made which value, and on the way back it goes through these notes. This problem builds one entry of them.

A `Value` holds a number and four things about it:

| | |
| --- | --- |
| `data` | the number |
| `grad` | the gradient that has arrived so far, 0 at first |
| `_prev` | the set of values that it was made from, empty for one that you made yourself |
| `_backward` | a function without arguments that hands `grad` on to them |

Write the three operations `a + b`, `a * b` and `a.tanh()`. Each returns a new `Value` with the right number and the right `_prev`, and gives it its own `_backward`. When that is called, it reads the gradient of the new value, multiplies it by the slope of the operation, and adds the result to the `grad` of each value it was made from.

### Example

A product, and one step back. The gradient of `y` is set by hand here; later an engine does that.

```python
x, w = Value(2.0), Value(-3.0)
y = x * w
y.grad = 10.0
y._backward()
print(y.data, x.grad, w.grad)
```

```text output
-6.0 -30.0 20.0
```

### Rules

- `_backward` adds to a gradient and never replaces it. In `x * x` the same value is on both sides and has to get both shares.
- Nothing happens on the way there. `_backward` reads the gradient of the new value when it is called, because only then is it known.
- One side may be an ordinary number, as in `x + 1` and `2 * x`. Make a `Value` of it.

### Hints

<details>
<summary>Hint 1: what `_backward` has to know</summary>

It has no arguments. But it needs both operands and the new value. A function that is defined inside another one still sees the variables of the outer one after that has returned.

</details>

<details>
<summary>Hint 2: the shape of each operation</summary>

Make a value of `other` if it is none. Make the new value. Define the function that adds to the gradients. Attach it to the new value. Return that.

</details>

<details>
<summary>Hint 3: the slope of tanh</summary>

It is $1 - \tanh^2(x)$, and you have $\tanh(x)$ already.

</details>

## Theory

### Notes that write themselves

After `y = x * w + b` there are two new values. `y` has `x * w` and `b` in its `_prev`, and `x * w` has `x` and `w`. Nobody had to draw this graph. It came into being because Python calls `__mul__` and `__add__` for `*` and `+`, and these leave their notes.

```text
x ──┐
    ├─ * ──┐
w ──┘      ├─ + ── y
b ─────────┘
```

Each value knows only its own step. The gradient for `w` comes from two such steps, one after the other, and that is the chain rule.

## Explanation

The function inside keeps `self`, `other` and `out` alive. Python calls this a closure. Because it looks up `out.grad` when it runs, it gets the gradient that has arrived by then. If you compute `g = out.grad` outside of it, you store the 0 from the beginning, and no gradient ever flows.

In `x * x`, `self` and `other` are one object. The first line adds `x.data * out.grad`, the second adds the same again, and together they are $2x$. With `=` instead of `+=` one share is lost. `_prev` is a set, so `x` is in it once, and that is fine: the two shares come from the function, not from the set.

PyTorch does the same with tensors. The function is called `grad_fn` there, and it is written in C++. The form of this class is that of [micrograd](https://github.com/karpathy/micrograd) by Andrej Karpathy.

## Afterwards

<details>
<summary>Why does `_backward` add to a gradient with `+=`?</summary>

A value can be used in several places, and its gradient is the sum of what each of them sends back. With `=` only the last one would be left.

</details>

<details>
<summary>When is the graph for the backward pass built, and by whom?</summary>

During the forward pass, by the operations themselves. Each leaves a note of its inputs and of how to hand on a gradient. An `if` or a loop in your program needs no treatment of its own, since only what really ran is written down.

</details>
