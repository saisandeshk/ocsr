---
name: systems-perf-fp16-bf16-representable-range
title: "Two ways to spend 16 bits"
tags: [mixed-precision, floating-point, performance]
difficulty: Intermediate
---

## Statement

Models are trained with numbers of 16 bits, because they take half the memory and are multiplied faster. There are two kinds. Both have a bit for the sign, and they divide the other 15 between size and precision in different ways:

| | bits for the exponent | bits for the digits | largest number | digits |
|---|---|---|---|---|
| float32 | 8 | 23 | $3.4 \cdot 10^{38}$ | about 7 |
| float16 | 5 | 10 | 65 504 | about 3 |
| bfloat16 | 8 | 7 | $3.4 \cdot 10^{38}$ | about 2 |

NumPy has no bfloat16, but it is a float32 with the last 16 of its bits cut off, so you can make it yourself.

**The cast.** `cast_to_dtype(x, dtype)` takes a float32 array and a name: `"float16"`, `"float32"` or `"bfloat16"`. For the first two it returns an array of that type. For `"bfloat16"` it returns a float32 array that holds the nearest numbers which bfloat16 has.

**What got lost.** `detect_underflow(original, casted)` is `True` where a number that was not 0 became 0. `detect_overflow(casted)` is `True` where a number became infinite. Both return boolean arrays.

### Example

Four numbers in float32, float16 and bfloat16. float16 loses the large one and the tiny one. bfloat16 keeps both, but it does not know the number 257: from 256 on it counts in steps of two.

```python
for number in (0.1, 257, 70_000, 1e-9):
    x = np.array([number], dtype=np.float32)
    half, brain = cast_to_dtype(x, "float16"), cast_to_dtype(x, "bfloat16")
    print(x[0], half[0], brain[0])
```

```text output
0.1 0.1 0.100097656
257.0 257.0 256.0
70000.0 inf 70144.0
1e-09 0.0 9.968062e-10
```

### Rules

- Cutting off the bits is not enough: round to the **nearest** number. If two are equally near, take the one whose last bit is 0, as every other rounding of floats does.
- `inf` and `nan` stay what they are, and so do the signs.
- A number too large for float16 becomes `inf` without a warning.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: look at the bits</summary>

`x.view(np.uint32)` shows the same bits as whole numbers, without a conversion. Which operation sets the last 16 of them to 0?

</details>

<details>
<summary>Hint 2: round by adding</summary>

To round a decimal number to tens, you can add 5 and cut the last digit off. What do you have to add here before you cut? A carry into the exponent is right: it leads to the next larger power of two.

</details>

<details>
<summary>Hint 3: the tie</summary>

With half a step added, a tie always goes up. Add one less than that, and it always goes down. Which bit of the number decides which one you want?

</details>

## Theory

### What the two kinds of bits do

A float is $\pm 1.f \cdot 2^e$. The exponent $e$ says between which powers of two the number lies. The digits $f$ divide this interval into equal steps, 1024 of them with 10 bits and 128 with 7. So the steps are relative: from 256 to 512, bfloat16 has steps of 2, and from 1 to 2 they are $1/128$.

With 8 bits for the exponent, bfloat16 reaches as far as float32. With 5 it ends at 65 504, and below $6 \cdot 10^{-8}$ there is only 0. Gradients are often smaller than that.

## Explanation

As a whole number, the bits of a positive float are in the same order as the floats themselves. So rounding the whole number to a multiple of $2^{16}$ rounds the float. `0x7FFF` is one less than half a step, and the last bit that is kept, `(bits >> 16) & 1`, adds the missing one if the number is odd. So a tie ends at the even neighbor. If ties always went up, sums of many rounded numbers would drift.

Rounding could turn a `nan` with small digits into `inf`, therefore `nan` is put back at the end.

Which kind is better for training? With float16, small gradients vanish, and one needs [loss scaling](systems-perf-loss-scaling). With bfloat16 the range is no problem, and that is why it is the usual choice on newer hardware. The price are the digits: $1 + 0.003$ is 1 in bfloat16. If the weights themselves were stored that way, most small updates would do nothing. So the weights are kept in float32, and only the products are computed with 16 bits.

## Afterwards

<details>
<summary>What is the difference between float16 and bfloat16?</summary>

bfloat16 has the range of float32 with only 2 to 3 digits. float16 has one digit more, but it ends at 65 504, and tiny numbers become 0.

</details>

<details>
<summary>Why are weights kept in float32 when a model is trained in bfloat16?</summary>

Near 1, bfloat16 has steps of 1/128. An update smaller than half a step would be lost each time.

</details>
