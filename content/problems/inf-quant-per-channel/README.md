---
name: inf-quant-per-channel
title: Multiply in whole numbers
tags: [quantization, matrix-multiplication, inference]
difficulty: Intermediate
---

## Statement

Weights in 8 bits save memory. The larger gain is in the multiplication: circuits for whole numbers of 8 bits are much smaller and need far less energy than those for floats. So one computes $y = W x$ with whole numbers, and turns only the result back into floats.

The rows of $W$ often have very different sizes. With a single scale for the whole table, the row with the largest weights decides, and a row of small ones is rounded to zeros. So each row gets its own:

$$s_m = \frac{\max_n |W_{mn}|}{127}, \qquad Q_{mn} = \text{round}\Big(\frac{W_{mn}}{s_m}\Big)$$

Write two functions.

`quantize_rows(W)` takes $(M, N)$ floats. Return the pair of $Q$, an `int8` array of the shape $(M, N)$, and the scales, $(M,)$.

`multiply(Q, scales, q, scale)` returns an approximation of $W x$, $(M,)$, as floats. `Q` and `scales` come from the first function. `q` is $x$ in whole numbers, an `int8` array of shape $(N,)$, and `scale` belongs to it. Compute all the sums in whole numbers, and multiply by the scales only at the end.

### Example

One row of large weights and one of tiny ones. A vector is a table with one row, so the first function can be used for `x` as well. With one scale for all, the second output would be 0.

```python
W = np.array([[50.0, -100.0, 75.0], [0.01, 0.02, -0.03]])
x = np.array([1.0, 0.5, -2.0])
Q, scales = quantize_rows(W)
q, scale = quantize_rows(x[None, :])
print(Q, scales.round(5).tolist())
print((W @ x).round(4).tolist())
print(multiply(Q, scales, q[0], scale[0]).round(4).tolist())
```

```text output
[[  63 -127   95]
 [  42   85 -127]] [0.7874, 0.00024]
[-150.0, 0.08]
[-150.0031, 0.0801]
```

### Rules

- Round to the nearest whole number. The tests contain no value exactly in the middle.
- A row of zeros gets the scale 1.
- The sums of the whole numbers have to be exact, also for thousands of columns.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: pull it out</summary>

In $y_m = \sum_n W_{mn} x_n$, replace both factors by scale times whole number. What can be pulled out of the sum?

</details>

<details>
<summary>Hint 2: how large do the sums get?</summary>

A single product can be $127 \cdot 127 = 16129$. In which type does NumPy compute `Q @ q` if both are `int8`?

</details>

## Theory

### Why a scale for each row, and not for each column

Put $W_{mn} \approx s_m Q_{mn}$ and $x_n \approx s\, q_n$ into the product:

$$y_m = \sum_n W_{mn} x_n \approx \sum_n s_m Q_{mn} \cdot s\, q_n = s_m\, s \sum_n Q_{mn} q_n$$

Neither $s_m$ nor $s$ depends on $n$, so both can be pulled out. What is left is a sum of whole numbers, and one multiplication of floats for each output.

A scale for each *column* depends on $n$. It would have to be multiplied before adding, once for each entry, and the gain would be gone.

## Explanation

NumPy computes the product of two `int8` arrays in `int8`. Everything beyond 127 wraps around, without a word. Processors have an instruction for this case, which multiplies 8-bit numbers and adds them up in 32 bits. That is enough for $2^{31} / 127^2 \approx 133{,}000$ columns.

This scheme is the common one: a scale for each row of the weights, called *per channel*, and one for the whole input. The weights are known in advance, so more scales cost nothing but a few bytes. For the [input](systems-perf-quantize-float32-to-int8), the range has to be guessed or measured.

On a chip of 2014, multiplying two 8-bit whole numbers took about a twentieth of the energy of multiplying two 32-bit floats. Fetching a number from the main memory took more than a hundred times as much as even the float. So the smaller size counts twice: less to compute, and less to move.

With 4 bits, a scale for each row is still too coarse. There one takes a scale for each group of 32 or so neighbors in a row, and adds up group by group.

## Afterwards

<details>
<summary>Why is a scale for each row of $W$ cheap in $y = Wx$?</summary>

It is the same for all terms of the sum, so it can be multiplied once at the end.

</details>

<details>
<summary>What happens in NumPy if you multiply two `int8` tables with `@`?</summary>

The result is `int8` as well, and wraps around. Convert to `int32` first.

</details>

<details>
<summary>What does one scale per row improve over one for the whole table?</summary>

Rows with small weights keep their digits, though another row has large ones.

</details>
