---
name: systems-perf-quantize-float32-to-int8
title: All 256 levels for numbers on one side
tags: [quantization, numerics, inference]
difficulty: Intermediate
---

## Statement

After a ReLU, no number is negative. A ladder that reaches [as far down as up](inf-quant-int8-symmetric) would waste half of its steps. So one shifts it: the smallest value should become $-128$, and the largest one 127. Then the number 0 lands somewhere in between, at the *zero point* $z$:

$$q = \text{round}\Big(\frac{x}{\text{scale}} + z\Big), \qquad x \approx \text{scale} \cdot (q - z)$$

One thing must not go wrong: 0 itself has to be a step of the ladder, exactly. So the range always includes 0. With $b$ bits, the ladder goes from $q_{\min} = -2^{b-1}$ to $q_{\max} = 2^{b-1} - 1$, and

$$\text{low} = \min(0, \min x), \quad \text{high} = \max(0, \max x), \quad \text{scale} = \frac{\text{high} - \text{low}}{q_{\max} - q_{\min}}, \quad z = \text{round}\Big(q_{\min} - \frac{\text{low}}{\text{scale}}\Big)$$

Write two functions. `x` is a float array of any shape.

`compute_scale_zero_point(x, num_bits=8)` returns the scale as a `float` and $z$ as an `int`.

`quantize(x, num_bits=8)` returns `(q, scale, zero_point)`, where `q` is an `int8` array with the shape of `x`.

### Example

Numbers on one side only get all 256 steps. Zeros come back as zeros, also if the range is lopsided. In the last one, all numbers lie near 100, and the range still begins at 0.

```python
for x in ([0.0, 1.0, 2.0, 5.1], [-0.3, 0.0, 1.0], [99.0, 100.0, 102.0]):
    q, scale, zero = quantize(np.array(x))
    back = scale * (q.astype(int) - zero)
    print(q, round(scale, 4), zero, back.round(3))
```

```text output
[-128  -78  -28  127] 0.02 -128 [0.  1.  2.  5.1]
[-128  -69  127] 0.0051 -69 [-0.301  0.     0.999]
[120 122 127] 0.4 -128 [ 99.2 100.  102. ]
```

### Rules

- `num_bits` lies between 2 and 8. With fewer than 8 bits, the numbers are still stored as `int8`.
- After rounding, cut `q` off at $q_{\min}$ and $q_{\max}$.
- If all values are 0, the scale is 1 and $z = q_{\min}$.
- The tests contain no value exactly in the middle between two steps.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: two unknowns</summary>

The ladder has two free numbers, the height of a step and the place of 0. Which two conditions fix them?

</details>

<details>
<summary>Hint 2: after rounding z</summary>

$z$ is rounded, so the largest value may end up at 128. What has to happen before the conversion to `int8`?

</details>

## Theory

### Where the two formulas come from

`low` should become $q_{\min}$ and `high` should become $q_{\max}$:

$$\frac{\text{low}}{\text{scale}} + z = q_{\min}, \qquad \frac{\text{high}}{\text{scale}} + z = q_{\max}$$

Subtract the first from the second, and $z$ is gone. What is left is the formula for the scale. Put it into the first one, and you have $z$.

This $z$ is not a whole number in general. Rounding it shifts the ladder by up to half a step, and in return $x = 0$ becomes exactly $z$, and comes back as exactly 0.

### Why the range has to include 0

If all values lie between 99 and 102, then $z = -128 - 99 / 0.0118$ would be far outside of the 256 numbers. Then 0 could not be stored at all.

## Explanation

Exact zeros matter because there are so many of them. After a ReLU, often half of all numbers are 0, and pictures and texts are filled up with zeros at the edges. If each of them came back as 0.01, a sum over thousands would be visibly off.

The shift is not free. In a product of two tables, $\sum (q_x - z_x)(q_w - z_w)$ has three extra terms. If the weights are symmetric, $z_w = 0$, most of them go away. That is why one mostly uses the shifted ladder for the outputs of layers, and the symmetric one for weights.

$q - z$ can be as large as 255, which does not fit into `int8`. NumPy wraps around without a warning. So convert to a wider type before subtracting, as the example does.

PyTorch uses these formulas as well, and also extends the range to include 0. If you leave this out and cut $z$ off at $-128$, an array of numbers near 100 comes back as nonsense: all values above the end of the ladder are cut off to the same number.

## Afterwards

<details>
<summary>What is the zero point of a quantization?</summary>

The whole number that stands for 0.

</details>

<details>
<summary>Why must 0 be represented exactly?</summary>

Zeros are very frequent, from ReLU and from padding, and a small error in each of them adds up.

</details>

<details>
<summary>When is a shifted ladder better than a symmetric one?</summary>

If the values are lopsided, for example never negative. The symmetric one would waste half of its steps.

</details>
