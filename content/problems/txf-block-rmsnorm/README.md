---
name: txf-block-rmsnorm
title: "RMSNorm: only the size, and enough bits for it"
tags: [transformers, normalization, mixed-precision]
difficulty: Intermediate
---

## Statement

[Layer norm](txf-block-layer-norm-forward) does two things: it moves the mean of a vector to 0 and brings its numbers to size 1. The second is what keeps a network in order, and most language models today do only that. Llama, Mistral and Gemma use RMSNorm, named after the root of the mean square, by which it divides.

Write `rmsnorm_forward(x, gamma, eps=1e-6)` for `x` of shape `(..., d)` and a learned `gamma` of shape `(d,)`:

$$y = \gamma \cdot \frac{x}{\sqrt{\frac{1}{d}\sum_{i} x_i^2 + \varepsilon}}$$

These models run in half precision, and that is the catch. The largest number of `float16` is 65504, and $300^2 = 90000$ is above it. So the squares have to be computed in a wider type. The result has the type of `x` again.

### Example

The size goes and the direction stays. The last vector is in half precision, and its squares would overflow there.

```python
x = np.array([[3.0, 4.0], [30.0, 40.0], [-3.0, 4.0]])
print(rmsnorm_forward(x, np.ones(2)).round(3))
half = np.array([300, 400], dtype=np.float16)
result = rmsnorm_forward(half, np.ones(2))
print(result, result.dtype)
```

```text output
[[ 0.849  1.131]
 [ 0.849  1.131]
 [-0.849  1.131]]
[0.8486 1.132 ] float16
```

### Rules

- The mean of the squares runs over the last axis, for each vector on its own.
- The mean of `x` is not subtracted.
- The result has the type of `x`: `float16`, `float32` or `float64`. For `float16`, compute in `float32` in between, and for the others in the type they have.
- A vector of zeros gives zeros. `x` stays as it was.

### Hints

<details>
<summary>Hint 1: read the name backward</summary>

The name RMS says what to do, from right to left: first the square, then the mean, then the root. Which of these needs `axis` and `keepdims`?

</details>

<details>
<summary>Hint 2: when to change the type</summary>

`np.sqrt(np.mean(x**2))` has gone wrong before the mean is taken. Which array has to be in `float32`, the squares or already `x`?

</details>

<details>
<summary>Hint 3: the wider of two types</summary>

`np.promote_types(a, b)` gives the smallest type that can hold both. What does it give for `float16` and `float32`, and what for `float64` and `float32`?

</details>

## Explanation

`x` is brought to at least `float32` first, everything is computed there, and the last step goes back to the type of `x`. If only the mean is taken in `float32`, it comes too late: `x**2` is already `inf`, and $x / \infty$ is 0. So the layer returns zeros instead of an error, and exactly for the vectors with the largest numbers.

Llama's own code does the same: it computes the norm in `float32` and converts the result back. NumPy can sum `float16` in a wider type by itself, but the square before it stays in half precision.

What is lost without the mean? If you add the same amount to all numbers of a vector, layer norm does not notice, and RMSNorm does. In practice that has not hurt, and it saves one pass over the numbers and the parameter `beta`.

## Afterwards

<details>
<summary>What does RMSNorm leave out, compared with layer norm?</summary>

The mean is not subtracted, and there is no learned shift. The vector is only divided by the root of its mean square.

</details>

<details>
<summary>Why is the norm computed in `float32` when the model runs in `float16`?</summary>

The squares overflow: `float16` ends at 65504, so any number from 256 on has an infinite square there. The result would be 0.

</details>
