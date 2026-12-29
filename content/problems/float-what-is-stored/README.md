---
name: float-what-is-stored
title: What the computer stores when you write 0.1 (floats, bit by bit)
tags: [floating point, numbers, bits]
difficulty: Intermediate
---

## Statement

In nearly every language, `0.1 + 0.2 == 0.3` is false. That is no error in the computer. It stores 64 bits, and with these it can write down only certain fractions. 0.1 is not among them, so it takes the nearest one. If you know which numbers exist and how the nearest is chosen, you can predict every such result to the last bit.

The 64 bits of a number are, from the highest to the lowest: one bit for the sign $s$, eleven bits for the exponent $E$, and 52 bits for a whole number $m$. The value is

$$(-1)^s \cdot (2^{52} + m) \cdot 2^{E - 1075}$$

Write three functions. The 64 bits are always given as a whole number between 0 and $2^{64} - 1$.

- `exact(bits)` returns the stored value as a `Fraction`.
- `nearest(x)` gets a `Fraction` and returns the bits of the stored number that is closest to it. If two are equally close, it takes the one whose $m$ is even.
- `add(a, b)` gets the bits of two numbers and returns the bits of what a processor has to deliver as their sum: the stored number closest to the exact sum.

Two functions are ready to use: `bits_of(x)` returns the 64 bits of a Python `float`, and `float_of(bits)` goes the other way.

### Example

What is really stored for 0.1. Then the famous sum, and how far apart the two sides are.

```python
from fractions import Fraction
print(exact(bits_of(0.1)))
print(float(exact(bits_of(0.1)) - Fraction(1, 10)))
total = add(nearest(Fraction(1, 10)), nearest(Fraction(2, 10)))
print(float_of(total), total - nearest(Fraction(3, 10)))
print(float_of(add(bits_of(2.0**53), bits_of(1.0))) == 2.0**53)
```

```text output
3602879701896397/36028797018963968
5.551115123125783e-18
0.30000000000000004 1
True
```

### Rules

- The exponent $E$ lies between 1 and 2046. There is one exception: the number 0 has only zeros as bits, and `exact(0)` is 0. No test uses numbers smaller than $2^{-1000}$ except 0, none larger than $2^{1000}$, and no infinities.
- If the exact sum in `add` is 0, the result is 0, with the sign bit 0.
- `nearest` works with fractions of any length, also with a numerator of several hundred digits. Python's own `float(x)` would give the right number, but writing it yourself is the task.

### Hints

<details>
<summary>Hint 1: take the number apart</summary>

`bits >> 52` removes the lowest 52 bits. `bits & (2**52 - 1)` keeps only these.

</details>

<details>
<summary>Hint 2: find the right power of two</summary>

For a positive $x$ you need the exponent $e$ with $2^{52} \le \frac{x}{2^e} < 2^{53}$. The lengths of numerator and denominator in bits tell $e$ up to 1. Then $\frac{x}{2^e}$ has to be rounded to a whole number.

</details>

<details>
<summary>Hint 3: the case that one forgets</summary>

What if $\frac{x}{2^e}$ is rounded up to $2^{53}$? Then the exponent has to grow by one. If you add the parts of the bit pattern with `+`, this happens by itself.

</details>

## Theory

### Which numbers exist

For a fixed $E$ the values are $2^{52}, 2^{52} + 1, \dots, 2^{53} - 1$, all times the same power of two. So between two neighboring powers of two there are always $2^{52}$ numbers, at equal distances. Between 1 and 2 the distance is $2^{-52}$, and between $2^{53}$ and $2^{54}$ it is 2. From there on, not even the odd whole numbers exist.

All these values are whole numbers times a power of two, so their denominators are powers of two. The denominator of $\frac{1}{10}$ has the factor 5. So 0.1 cannot be stored, whatever the number of bits.

### How large the error can be

Let $\frac{x}{2^e}$ lie between $2^{52}$ and $2^{53}$. Rounding to a whole number changes it by at most $\frac{1}{2}$. Relative to $x$ this is at most

$$\frac{1/2}{2^{52}} = 2^{-53} \approx 1.1 \cdot 10^{-16}$$

This bound holds for every $x$, large or small. It is the promise on which all numerical mathematics is built: for each single operation, the stored result is $(\text{exact result}) \cdot (1 + \delta)$ with $|\delta| \le 2^{-53}$.

## Explanation

`add` computes the sum exactly and rounds once. The standard IEEE 754 of 1985 demands this from every processor for $+$, $-$, $\cdot$, $/$ and the square root. A processor has cleverer ways, but the result must be the same as with exact fractions, to the last bit. This is why the tests can compare your function with the machine.

In the example, 0.1 and 0.2 are both stored slightly too large, and 0.3 is stored slightly too small. The sum of the two is rounded once more, and lands on the next number above the stored 0.3. The difference is 1 in the last bit.

$2^{53} + 1$ lies exactly between two stored numbers. The rule of the even $m$ sends it down to $2^{53}$. If ties were always rounded up, long sums would drift upward. With the even rule it is up about as often as down.

## Afterwards

<details>
<summary>Why can 0.1 not be stored exactly in binary?</summary>

Stored numbers have a power of two as their denominator. The denominator of 1/10 contains the factor 5.

</details>

<details>
<summary>How large is the relative error of a single operation with 64-bit floats?</summary>

At most 2⁻⁵³, about 1.1 · 10⁻¹⁶.

</details>

<details>
<summary>What is the first positive whole number that a 64-bit float cannot hold?</summary>

2⁵³ + 1, that is 9 007 199 254 740 993. From 2⁵³ on, the distance of neighbors is 2.

</details>
