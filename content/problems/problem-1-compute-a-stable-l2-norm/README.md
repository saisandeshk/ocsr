---
name: problem-1-compute-a-stable-l2-norm
title: The length of a vector whose squares do not fit
tags: [numerics, linear-algebra, overflow]
difficulty: Beginner
---

## Statement

The vector $(3 \cdot 10^{200},\ 4 \cdot 10^{200})$ has the length $5 \cdot 10^{200}$, a perfectly good number. But who computes it as

$$\lVert x \rVert = \sqrt{x_1^2 + x_2^2 + \dots}$$

gets infinity. The squares are near $10^{401}$, and the largest float is $1.8 \cdot 10^{308}$. With $10^{-200}$ the squares are rounded to 0, and so is the length. The result would fit, only the way there does not. It is worse with the small number formats used in training: in 16 bits, squares overflow from 256 on.

Write two functions. `x` is $(N,)$.

`length(x)` returns $\lVert x \rVert$ as a `float`.

`direction(x)` returns $x / \lVert x \rVert$, $(N,)$, the vector of length 1 that points the same way.

### Example

Very large, very small, and in 16 bits.

```python
print(length(np.array([5e200, 12e200])), length(np.array([3e-200, 4e-200])))
print(direction(np.array([3e-200, -4e-200])))
x = np.array([300, 400], dtype=np.float16)
print((x**2).sum(), length(x))
```

```text output
1.3e+201 5e-200
[ 0.6 -0.8]
inf 500.0
```

### Rules

- The result has to be right whenever it fits into a float, whatever the size of the entries. The tests allow a relative error of `1e-12`, and `1e-3` for input in 16 bits.
- A vector of zeros has the length 0. Its direction is again a vector of zeros.
- `x` may hold whole numbers, whose squares can overflow as well. All entries are finite.
- `np.linalg.norm` and `math.hypot` are not allowed. `x` is not changed.

### Hints

<details>
<summary>Hint 1: other units</summary>

You measure a length of $3 \cdot 10^{200}$ millimeters. In which unit would the numbers be handy? How do you find such a unit for any `x`?

</details>

<details>
<summary>Hint 2: zeros</summary>

By what would you divide a vector of zeros?

</details>

## Theory

### A factor can be pulled out

For every $s > 0$,

$$\sqrt{\sum_i x_i^2} = \sqrt{s^2 \sum_i \Big( \frac{x_i}{s} \Big)^2} = s\, \sqrt{\sum_i \Big( \frac{x_i}{s} \Big)^2}$$

Take $s = \max_i |x_i|$. Then every $x_i / s$ lies between $-1$ and 1, and at least one of them is $\pm 1$. So the sum lies between 1 and $N$. It can neither overflow nor vanish. Small entries may still be rounded to 0 when squared, but only if they are so small beside the largest one that they play no part.

The result is $s$ times a number between 1 and $\sqrt{N}$. It overflows only if the true length does.

## Explanation

The same trick, taking out the largest one first, appears wherever numbers of very different sizes meet. The [softmax](problem-133-softmax-temperature) subtracts the largest score before it takes exponentials, which is the same thing in logarithms.

`np.linalg.norm` does *not* do this for plain vectors. It takes the root of the dot product, and returns `inf` for the first example. The routine `nrm2` in the BLAS libraries and `math.hypot` do it right.

In 16 bits, the largest number is 65,504. Gradients are often stored like this, and [clipping them](dl-training-gradient-clipping) needs their length. So programs convert to 32 bits before they square. Whole numbers are treacherous in another way: with 64 bits they overflow without any warning, and the sum of two squares can come out negative.

Dividing by the length is common too: for cosine similarities, or in layers that normalize. There one usually adds a small number below the line instead of asking for zeros. This changes very short vectors a little.

## Afterwards

<details>
<summary>Why can computing the length of a vector fail though the length is a normal number?</summary>

The squares on the way can be too large or too small for the number format.

</details>

<details>
<summary>How do you compute $\sqrt{\sum x_i^2}$ without overflow?</summary>

Divide by the largest absolute value, compute the length of that, and multiply it back.

</details>

<details>
<summary>From which value on does a square overflow in 16-bit floats?</summary>

From 256 on. The largest number is 65,504.

</details>
