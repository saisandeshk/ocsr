---
name: dl-activation-hardtanh
title: A clip stops the gradient as well
tags: [deep-learning, activations]
difficulty: Beginner
---

## Statement

Hardtanh keeps a number between two limits and passes it on unchanged in between. The same clip turns up all over deep learning: as ReLU6 in networks for phones, with the limits 0 and 6, and wherever somebody keeps a prediction inside a range. It has a side effect that the output does not show. A number outside the limits gets no gradient, so nothing pulls it back.

**Forward.** `hardtanh(x, min_val=-1.0, max_val=1.0)` returns, element by element,

$$y = \min(\text{max\_val},\ \max(\text{min\_val},\ x))$$

**Backward.** `hardtanh_backward(grad_output, x, min_val=-1.0, max_val=1.0)` gets $\partial L / \partial y$ and the input $x$, and returns $\partial L / \partial x$.

### Example

The first and the last input lie outside. Their gradients are lost, however large they are.

```python
x = np.array([-7.0, -0.5, 0.25, 7.0])
print(hardtanh(x))
print(hardtanh_backward(np.array([9.0, 1.0, 2.0, 9.0]), x))
```

```text output
[-1.   -0.5   0.25  1.  ]
[0. 1. 2. 0.]
```

### Rules

- `min_val` is smaller than `max_val`. `hardtanh(x, 0, 6)` is ReLU6.
- At exactly the limits the slope is 0, as in PyTorch's `hardtanh`.
- `x` may have any shape, `float32` stays `float32`, and nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: three pieces</summary>

Draw the function from -3 to 3. It has three straight pieces. What is the slope of each?

</details>

<details>
<summary>Hint 2: which elements pass</summary>

An element passes its gradient on when two conditions hold at once. NumPy joins two arrays of booleans with `&`, and each comparison needs its own parentheses.

</details>

<details>
<summary>Hint 3: from booleans to a gradient</summary>

Multiplying the gradient by the array of booleans keeps it where both conditions hold, and makes it 0 elsewhere.

</details>

## Theory

### When a clip gets in the way

Suppose a network has to predict 0.9 and you clip its output to the range from 0 to 1. If it starts at 1.4, the clipped output is 1, the loss says "too high by 0.1", and the gradient for the 1.4 is 0. The network never learns that it is wrong. Without the clip, or with a sigmoid, the gradient would be there.

So a clip belongs behind the loss, where a finished prediction is shown or stored. In the training itself, use it only where losing the gradient is what you want.

## Explanation

The slope is 1 between the limits and 0 outside. As with ReLU, the backward pass is a mask made from the input, with two conditions in place of one. ReLU itself is the case with the limits 0 and infinity.

What happens exactly at a limit is a convention. PyTorch's `hardtanh` takes 0 there, and its `clamp` takes 1. For a value that has been clipped before and is clipped again, this makes a difference.

## Afterwards

<details>
<summary>What gradient does a value get that was clipped?</summary>

It is 0. The output does not change when the input moves a little, so nothing pulls the value back into the range.

</details>

<details>
<summary>You clip the output of a regression to the range from 0 to 1 before the loss. What can go wrong?</summary>

Every prediction that lies outside gets the gradient 0 and is never corrected. Take the loss of the value before the clip, and clip only what you show.

</details>
