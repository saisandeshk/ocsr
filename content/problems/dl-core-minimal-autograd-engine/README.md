---
name: dl-core-minimal-autograd-engine
title: One call for the whole graph
tags: [deep-learning, autograd]
difficulty: Advanced
---

## Statement

`loss.backward()` is the line in which all the learning happens. You have its parts: [values](dl-core-graph-node) that know how to hand on their gradient, and [an order](dl-core-topological-sort) in which each of them has got all of its own before it does.

Write `backward(root)`. Afterwards, every value that `root` was made from holds in `grad` how much `root` changes with it.

There is one thing to think about. In training, the call comes again and again, and what it does to the gradients that are there already is a decision. This function takes the one that PyTorch has taken:

- The **leaves**, values that were not made from others, keep what they have, and the new gradient is added. Two calls give twice the gradient.
- The **inner values** start each call at 0. What an earlier call has left in them must not flow again.

### Example

A neuron with one input: $y = \tanh(x w + b)$. The second call adds the same gradient to `w` once more.

```python
x, w, b = Value(0.5), Value(-3.0), Value(2.0)
y = (x * w + b).tanh()
backward(y)
print(round(y.data, 3), round(w.grad, 3), round(b.grad, 3))
backward(y)
print(round(w.grad, 3))
```

```text output
0.462 0.393 0.786
0.786
```

### Rules

- The gradient of `root` is 1, however often it is called: `root` changes with itself one to one.
- It works for a chain of 20,000 values. `build_topo_order` does.

### Hints

<details>
<summary>Hint 1: the first gradient</summary>

Every `_backward` multiplies the gradient of its value. If all of them are 0 at the beginning, what comes out? Which one do you know without computing anything?

</details>

<details>
<summary>Hint 2: how you tell a leaf</summary>

A value that was made from others has them in its `_prev`.

</details>

<details>
<summary>Hint 3: the direction</summary>

In the list, a value stands behind everything it was made from. The gradients go the other way.

</details>

## Theory

### Why inner values start again

Take $y = 2x$ and then $z = 3y$, so $\partial z / \partial x = 6$. The first call gives `y` the gradient 3 and `x` the gradient 6. If nothing is set back, the second call adds 3 to the 3 in `y` and hands on $2 \cdot 6 = 12$, and `x` ends at 18 instead of 12. The old gradient of `y` has flowed a second time.

### Why leaves go on adding

If a batch is too large for the memory, one can cut it into parts, call `backward` for each, and let the gradients of the weights add up before the optimizer takes its step. That works because leaves are never set back by themselves. The price is a line that everybody forgets once: `optimizer.zero_grad()`.

## Explanation

First every value that has something in `_prev` gets the gradient 0, then `root` gets 1, then each `_backward` is called from the end of the list to its beginning. The order of the first two matters, since `root` is an inner value itself.

PyTorch does not even keep the gradients of inner values. It frees them as soon as they have been handed on, which saves memory, and that is why `h.grad` of a hidden layer is `None` unless you ask for it with `h.retain_grad()`. It also frees what the operations have kept for the way back. A second call on the same graph then fails with "Trying to backward through the graph a second time", and `retain_graph=True` prevents that.

With `+`, `*` and `tanh` alone, this engine can train a network. A learning step is `w.data -= rate * w.grad` for every weight, and the last test does it.

## Afterwards

<details>
<summary>What happens in PyTorch if you forget `optimizer.zero_grad()`?</summary>

The gradients of the weights add up over all steps. Each step then goes along the sum of all earlier gradients, and the training becomes unstable.

</details>

<details>
<summary>Why is the first gradient, that of the loss, 1?</summary>

It says how much the loss changes with itself. All others are computed from it by multiplying with the slopes along the way.

</details>

<details>
<summary>Why is `h.grad` of a hidden layer `None` after `loss.backward()`?</summary>

PyTorch keeps the gradients of leaves only. Those of inner values are freed when they have been handed on, unless you call `h.retain_grad()` before.

</details>
