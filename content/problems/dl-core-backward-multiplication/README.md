---
name: dl-core-backward-multiplication
title: Each factor gets the other one
tags: [deep-learning, autograd]
difficulty: Beginner
---

## Statement

In $z = a \cdot b$ the effect of `a` depends on `b`. If `b` is 3, a small change of `a` moves `z` by three times as much. So

$$\frac{\partial L}{\partial a} = \frac{\partial L}{\partial z} \cdot b \qquad\qquad \frac{\partial L}{\partial b} = \frac{\partial L}{\partial z} \cdot a$$

Here the way back needs something from the way there for the first time: the values of both factors. This is why training a network takes so much more memory than using it. Every operation that multiplies keeps its inputs until the gradient has come back to it.

Write `mul_backward(grad_output, a, b)`. It returns the tuple `(grad_a, grad_b)`. `a` and `b` are numbers or arrays, multiplied element by element, and one of them may have been stretched to fit the other, as a scale for each feature is. `unbroadcast` from [the problem on sums](dl-core-backward-addition) is there for you.

### Example

A batch of two items, and a scale for each of the three features. Where the scale is 0, the batch gets no gradient. The scale gets the sum of the batch over its items.

```python
batch = np.array([[1, 2, 3], [4, 5, 6]])
scale = np.array([10, 1, 0])
grad_batch, grad_scale = mul_backward(np.ones((2, 3)), batch, scale)
print(grad_batch)
print(grad_scale)
```

```text output
[[10.  1.  0.]
 [10.  1.  0.]]
[5. 7. 9.]
```

### Rules

- Every gradient has the shape of its input.
- `grad_output` belongs to $z$: it is different for every element, also where an input was stretched.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: without arrays</summary>

Take three numbers: `grad_output` is 2, `a` is 5 and `b` is 3. By how much does `z` change when `a` grows by 0.1? And by how much does the loss change then?

</details>

<details>
<summary>Hint 2: multiply or add up first?</summary>

A scale $s_0$ was used for item 0 and for item 1. Each time it met another value and another gradient. Write down its gradient as a sum of two products. Can you add up the gradients first and multiply afterwards?

</details>

<details>
<summary>Hint 3: the order</summary>

The product of `grad_output` with the other factor has the shape of $z$. Then `unbroadcast` brings it to the shape of the input.

</details>

## Theory

### The rule from a small step

Let `a` grow by $h$ while `b` stays. Then $z$ grows by $(a + h)\,b - a\,b = h\,b$, which is `b` times the step. The same holds the other way around.

If both factors are the same number, $z = x \cdot x$, then `x` is used twice and gets both shares: $x + x = 2x$ times the gradient for $z$. The rule for squares follows from the one for products and from adding up.

## Explanation

The order matters where something was stretched. For a scale $s_j$ the gradient is $\sum_i G_{ij}\, x_{ij}$, a sum of products. If you sum $G$ first and multiply then, you get $\big(\sum_i G_{ij}\big)$ times something of which there are several, one for each item.

Because the factors are needed later, they must not change in between. PyTorch counts how often a tensor was written to. If a factor was changed between the forward and the backward pass, it stops with "one of the variables needed for gradient computation has been modified by an inplace operation". Computing with the new value would give a wrong gradient without a word.

## Afterwards

<details>
<summary>Why does the backward pass of a product need the inputs, and that of a sum not?</summary>

The slope of a product for one factor is the other factor. The slope of a sum is 1, whatever the inputs are.

</details>

<details>
<summary>PyTorch says that a variable needed for gradient computation has been modified by an inplace operation. What has happened?</summary>

An operation kept one of its inputs for the way back, and something wrote into that input, with `x += 1` for example. The gradient would have been computed from the new value.

</details>
