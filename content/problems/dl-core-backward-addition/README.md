---
name: dl-core-backward-addition
title: The gradient of a sum, and of what was stretched
tags: [deep-learning, autograd]
difficulty: Beginner
---

## Statement

Backpropagation goes through a computation from its end to its beginning. At every operation it knows how much the loss changes with the output, and asks how much it changes with each input. For $z = a + b$ the answer is short: a small change of `a` moves `z` by the same amount. So the gradient for `a` is the gradient for `z`, and the one for `b` is too.

With arrays there is one more thing to do. NumPy stretches the smaller one: a bias of shape `(3,)` is added to every row of a batch of shape `(2, 3)`. One number of the bias then moves a whole column of `z`, and its gradient is the sum over that column.

**Undo the stretching.** `unbroadcast(grad, shape)` takes a gradient that has the shape of the result, and returns the one for an input of the shape `shape`. It adds up along every axis on which that input was stretched.

**Use it.** `add_backward(grad_output, shape_a=(), shape_b=())` returns the tuple `(grad_a, grad_b)` for $z = a + b$, where `grad_output` is $\partial L / \partial z$. A single number has the shape `()`.

### Example

A batch of two items and a bias. The batch gets the gradient as it came. Every number of the bias was used in both rows, so it gets the sum of two.

```python
grad_output = np.array([[1, 2, 3], [4, 5, 6]])
grad_batch, grad_bias = add_backward(grad_output, (2, 3), (3,))
print(grad_batch)
print(grad_bias)
```

```text output
[[1 2 3]
 [4 5 6]]
[5 7 9]
```

### Rules

- The gradient for an input has exactly the shape of that input. An input of shape `(2, 1)` gets one of shape `(2, 1)`, not `(2,)`.
- Broadcasting does two things: it puts new axes in front, and it stretches axes of length 1. Undo both.
- `grad_output` is not changed.

### Hints

<details>
<summary>Hint 1: follow one number</summary>

Write down the six elements of $z$ for a batch of shape `(2, 3)` and a bias $(b_0, b_1, b_2)$. In which of them does $b_1$ appear? What does each of them send back to it?

</details>

<details>
<summary>Hint 2: two kinds of axes</summary>

Compare the two shapes from the right, as NumPy does. Which axes does the result have that the input does not have at all? Which ones does the input have with length 1?

</details>

<details>
<summary>Hint 3: one sum</summary>

`sum` takes several axes at once, as a tuple. With `keepdims=True` they stay, with length 1, and you can count them in one numbering. How do you get from there to `shape`?

</details>

## Theory

### Why it is a sum

The bias $b_j$ goes into the elements $z_{0j}, z_{1j}, \dots$ of its column. If it changes by $h$, all of them change by $h$, and the loss changes by

$$h \, \frac{\partial L}{\partial z_{0j}} + h \, \frac{\partial L}{\partial z_{1j}} + \dots$$

Divide by $h$, and the gradient is the sum over the column. Whatever is used in several places collects a gradient from each of them. This one rule is behind the shared bias here, behind the weights that every item of a batch goes through, and behind the `+=` in every engine that computes gradients.

## Explanation

Broadcasting lines up the shapes at their right ends. So the axes that are new are the first `grad.ndim - len(shape)` ones, and an axis `i` of the input is axis `new + i` of the result. The solution sums over both kinds in one step and keeps them with length 1. `reshape(shape)` then removes only the new ones, since all other lengths are right already.

What goes wrong most often is an input of shape `(2, 1)`. A `sum(axis=1)` without `keepdims` gives `(2,)`. NumPy adds that to `(2, 1)` without a complaint and makes a `(2, 2)` out of it, and the mistake shows up two layers later.

It is a sum also when the loss is a mean. The division by the number of items is then already in `grad_output`.

PyTorch does the same inside its engine after every operation that broadcasts, and offers it as `tensor.sum_to_size(shape)`.

## Afterwards

<details>
<summary>A bias of shape `(3,)` is added to a batch of shape `(8, 3)`. What shape does its gradient have, and how is it made?</summary>

`(3,)`. It is the sum of the eight rows of the gradient for the result, because every number of the bias was used eight times.

</details>

<details>
<summary>What is the gradient of something that a computation uses in several places?</summary>

The sum of what each of these places sends back.

</details>
