---
name: inf-quant-fp8-blockwise
title: Eight bits with a moving point
tags: [quantization, floating-point, numerics]
difficulty: Advanced
---

## Statement

With 8-bit whole numbers, every step has the same height. A large weight is stored very exactly, and a small one beside it becomes 0. But 8 bits can also hold a tiny floating-point number: 1 bit for the sign, 4 for the exponent $e$ and 3 for the digits $f$. This format is called *E4M3*. Its numbers are

$$\pm \Big(1 + \frac{f}{8}\Big) \cdot 2^e, \quad f = 0, \dots, 7, \quad e = -6, \dots, 8, \qquad \text{and} \qquad \pm \frac{f}{8} \cdot 2^{-6}$$

The largest one that is used is 448. There are 8 steps between 1 and 2, 8 between 2 and 4, and 8 between 4 and 8.

448 is not much. So one cuts a table into square blocks and scales each of them such that its largest entry just fits.

Write two functions.

`to_fp8(x)` rounds each entry of a float array of any shape to the nearest number of this format. Anything beyond $\pm 448$ becomes $\pm 448$. Return floats.

`quantize_blocks(W, size)` takes a table $(M, N)$. Divide each block of `size` × `size` entries by its scale, which is its largest absolute value divided by 448. Round with `to_fp8`, and multiply by the scale again. Return the pair of the resulting table, $(M, N)$, and the scales, $(M / \text{size}, N / \text{size})$.

### Example

Near 1 the steps are $\frac{1}{8}$, near 300 they are 32, and near 0.001 they are $\frac{1}{512}$. In the block, 0.013 survives next to 100. In 8-bit whole numbers it would be 0.

```python
print(to_fp8(np.array([1.05, 1.1, 300.0, 1000.0, 0.0012, 0.0005])).tolist())
W = np.array([[100.0, 0.013], [-3.0, 0.2]])
back, scales = quantize_blocks(W, 2)
print(back.round(4).tolist(), scales.round(4))
print((np.round(W / (100 / 127)) * (100 / 127)).round(4).tolist())
```

```text output
[1.0, 1.125, 288.0, 448.0, 0.001953125, 0.0]
[[100.0, 0.0131], [-2.9018, 0.1953]] [[0.2232]]
[[100.0, 0.0], [-3.1496, 0.0]]
```

### Rules

- `size` divides both sides of the table.
- A block of zeros gets the scale 1.
- The tests contain no value exactly in the middle between two numbers of the format.
- Nothing that is passed in gets changed. There are no warnings, not even for zeros.

### Hints

<details>
<summary>Hint 1: how high is a step here?</summary>

Between $2^e$ and $2^{e+1}$ there are 8 steps of the same height. If you know $e$, you can round as on an even ladder.

</details>

<details>
<summary>Hint 2: finding the exponent</summary>

`np.frexp(x)` returns $m$ and $e$ with $|m|$ between $\frac{1}{2}$ and 1, and $x = m \cdot 2^e$. How does its $e$ differ from the one above?

</details>

<details>
<summary>Hint 3: blocks</summary>

Reshape the table to $(M / \text{size}, \text{size}, N / \text{size}, \text{size})$. Which two axes run within a block?

</details>

## Theory

### The same number of digits everywhere

A number between $2^e$ and $2^{e+1}$ has the step $2^e / 8$, so it is off by at most $2^e / 16$. Divided by the number itself, which is at least $2^e$, that is at most

$$\frac{2^e / 16}{2^e} = \frac{1}{16}$$

So the *relative* error is about 6% at most, for 300 as for 0.02. On an even ladder it is the *absolute* error that is the same for all.

This holds from $2^{-6}$ up to 448, over a factor of 28,672. An even ladder of 127 steps gives 6% only from its eighth step on, which is a factor of 16.

### Below the smallest exponent

If the exponents ended at $2^{-6}$, there would be a hole between $2^{-6}$ and 0, eight times as wide as the steps above it. So the lowest steps, of the height $2^{-6} / 8 = 2^{-9}$, go on evenly down to 0. These numbers have fewer digits the smaller they are. Below $2^{-10}$, everything becomes 0.

## Explanation

Weights are mostly small, with a few large ones. A floating-point format has its steps close together near 0, where most of the weights are. That suits training in particular, where gradients spread over many powers of ten.

The price is paid at the top. Between 256 and 448 there are only 6 steps left, while an even ladder would have dozens there.

Graphics processors since 2022 multiply in this format. One of the large open models of 2024 was trained with it, with one scale for each block of 128 × 128 weights. The accumulation of the products is done in 32 bits, as with [whole numbers](inf-quant-per-channel).

With the usual rule, the largest number would be $1.875 \cdot 2^8 = 480$. That bit pattern stands for `nan` here, and infinity does not exist at all. With so few patterns, each one counts.

Rounding the digits and forgetting the lower end is the typical mistake. The result then looks more exact than 8 bits can be.

## Afterwards

<details>
<summary>What stays the same for all sizes in a floating-point format: the absolute or the relative error?</summary>

The relative one. For E4M3 it is at most about 6%.

</details>

<details>
<summary>What are the 8 bits of E4M3 used for?</summary>

1 for the sign, 4 for the exponent and 3 for the digits.

</details>

<details>
<summary>Why does each block get a scale of its own?</summary>

The largest number is only 448. With the scale, each block uses the whole range, and a large weight disturbs only its own block.

</details>
