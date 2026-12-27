---
name: rl-alignment-qlora-quantized-lora
title: "QLoRA: the frozen part in 8 bits"
tags: [fine-tuning, lora, quantization, llm]
difficulty: Intermediate
---

## Statement

With [LoRA](rl-alignment-lora-low-rank-adapters), the large matrix only stands there and is read. So it does not need 32 bits for each number. QLoRA stores it rounded to a coarse grid and computes with that. The two thin matrices keep their full precision, because they learn in tiny steps. This is how a model with many billion weights can be fine-tuned on a single graphics card.

You store whole numbers from -128 to 127, 8 bits each, and one scale:

$$q = \text{round}(w / s) \qquad\qquad w \approx s \cdot q$$

- `compute_int8_scale(weight, per_row=False)` returns the scale with which the largest absolute value becomes 127, as a `float`. With `per_row=True` each row of the matrix `(out, in)` gets its own, as an array `(out, 1)`.
- `quantize_int8(weight, scale)` returns the whole numbers, as `np.int8`.
- `dequantize_int8(quantized_weight, scale)` returns the approximate weights, as `np.float32`.
- `qlora_linear_forward(x, quantized_weight, scale, lora_A, lora_B, alpha, rank)` is the LoRA layer without a bias on the stored matrix. The result is `(N, out)`.

`lora_forward(x, base_weight, base_bias, lora_A, lora_B, alpha, rank)` is there for you. It returns the output and a cache, and it accepts `None` for the bias.

### Example

One large number in the first row, and small ones otherwise. With one scale for the whole matrix, the small ones all turn into 0. With a scale for each row, the second row survives.

```python
W = np.array([[12.7, 0.01], [0.04, -0.03]])
for per_row in (False, True):
    scale = compute_int8_scale(W, per_row)
    q = quantize_int8(W, scale)
    print(q.tolist())
    print(dequantize_int8(q, scale).round(4))
```

```text output
[[127, 0], [0, 0]]
[[12.7  0. ]
 [ 0.   0. ]]
[[127, 0], [127, -95]]
[[12.7     0.    ]
 [ 0.04   -0.0299]]
```

### Rules

- Numbers beyond the grid are cut off at -128 and 127. A cast to `int8` alone would let 130 come out as -126.
- A matrix or a row of zeros gets the scale 1. Otherwise you would divide by 0.
- `dequantize_int8` must not multiply in 8 bits.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: three steps and their order</summary>

Divide, round, cut off, cast. What goes wrong if the cast comes before the cut?

</details>

<details>
<summary>Hint 2: a scale that fits every row</summary>

Which axis disappears when you look for the largest value of each row? What does the scale need so that it still can be divided into the matrix?

</details>

<details>
<summary>Hint 3: the layer is there already</summary>

The LoRA layer wants a matrix of ordinary numbers. You have a function that makes one.

</details>

## Theory

### How large the error is

Rounding moves a number by half a step at most, so $|w - s q| \le s / 2$. And $s$ is the largest value of the matrix divided by 127. So a single outlier makes the grid coarse for everybody. The remedy is to divide the matrix into parts and to give each its own scale. That costs one more number for each part, and an outlier spoils only its neighbors.

## Explanation

The whole numbers are turned back for the computation, and thrown away afterwards. This costs time in each step, and saves memory all the time: the stored matrix takes 1 byte for a weight instead of 4.

The adapter never sees the original matrix. It learns beside the rounded one, and so it also learns to make up for a part of the rounding error. That is why one should add the adapter to the same rounded matrix with which it was trained.

The real QLoRA goes down to 4 bits. It has a scale for every 64 weights. Its 16 values are not evenly spaced but dense around 0, where most weights lie. It is called NF4. A cast like the one here is known as absmax quantization.

## Afterwards

<details>
<summary>Why may the base be rounded in QLoRA, but not the adapter?</summary>

The base is frozen and only read. The adapter learns in steps that are much smaller than the grid. Rounded, it would stand still.

</details>

<details>
<summary>What does one very large weight do to a matrix that is stored with a single scale?</summary>

It makes the grid coarse, and the small weights fall on 0. With a scale for each row or block, only its neighbors suffer.

</details>
