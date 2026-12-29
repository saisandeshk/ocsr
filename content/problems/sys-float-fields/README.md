---
name: sys-float-fields
title: Take a float apart, and round one into place (IEEE 754)
tags: [floating point, bits, numbers]
difficulty: Advanced
---

## Statement

A `float` counts up to 16,777,216 without a gap, and then leaves out 16,777,217. To see why, one has to know what its 32 bits say. They have three parts: one bit for the sign, $k = 8$ bits for the exponent, and $n = 23$ bits for the fraction. All formats of IEEE 754 are made in this way, with other $k$ and $n$.

Let $s$, $E$ and $F$ be the three parts, read as unsigned numbers, and $B = 2^{k-1} - 1$ the *bias*. The value is

$$
v = (-1)^s \cdot \begin{cases}
F \cdot 2^{1 - B - n} & \text{if } E = 0 \\
(2^n + F) \cdot 2^{E - B - n} & \text{if } 0 < E < 2^k - 1
\end{cases}
$$

If $E = 2^k - 1$, all ones, then it is infinity for $F = 0$, and otherwise no number (NaN).

Write two functions. A pattern is a whole number with $1 + k + n$ bits.

- `decode(pattern, k, n)` returns the exact value as a `Fraction`, or one of `math.inf`, `-math.inf` and `math.nan`.
- `encode(value, k, n)` returns the pattern of the number that lies nearest to a `Fraction`. If two are equally near, it is the one whose $F$ is even.

### Example

```python
from fractions import Fraction

print(hex(encode(Fraction(1), 8, 23)), hex(encode(Fraction(-5, 2), 8, 23)))
print(decode(encode(Fraction(16_777_217), 8, 23), 8, 23))
print(decode(encode(Fraction(1, 10), 8, 23), 8, 23))
print(*[decode(p, 3, 2) for p in range(16)])
```

```text output
0x3f800000 0xc0200000
16777216
13421773/134217728
0 1/16 1/8 3/16 1/4 5/16 3/8 7/16 1/2 5/8 3/4 7/8 1 5/4 3/2 7/4
```

The last line shows a tiny format with 6 bits, from pattern 0 on. The numbers rise with the patterns, and the steps between them double each time $F$ begins again.

### Rules

- `encode` rounds to nearest as if the exponents had no upper end. If the result needs an exponent that does not exist, it is infinity, with the sign of the value.
- A value that is nearer to 0 than to any other number gives 0. If it is negative, the sign bit is set all the same: this is the pattern of $-0$. The value 0 itself gives the pattern 0.
- `decode` returns `Fraction(0)` for both zeros.
- $k$ is at least 2 and $n$ at least 1.
- Compute with whole numbers and with `Fraction` only. A `float` on the way would round before you do.

### Hints

<details>
<summary>Hint 1: which exponent does a value have?</summary>

The largest $e$ with $2^e \le |v|$. `bit_length` of numerator and denominator gives it up to an error of one. Which is the smallest $e$ that you may use?

</details>

<details>
<summary>Hint 2: count in the size of one step</summary>

Near a value with the exponent $e$, two neighbors differ by $2^{e-n}$. How many such steps is the value? That is a fraction, and `round` of a `Fraction` rounds halves to the even side.

</details>

<details>
<summary>Hint 3: when rounding leads into the next exponent</summary>

The patterns follow each other in the order of their values. If $F$ overflows, a carry runs into $E$, and the result is still right. So add the number of steps to a pattern, and do not put the parts together one by one.

</details>

## Theory

### Why the first 1 is not stored

A number in base 2 that is not 0 begins with a 1, since there is no other digit. So one leaves it out and gains a bit. The price is that nothing stands for 0. That is why the exponent field 0 has its own rule, without the hidden 1.

This rule has a second effect. With the hidden 1 everywhere, the gap between 0 and the smallest number would be $2^n$ times as wide as the next one. The numbers with $E = 0$ fill it in equal steps. They are called *denormalized*, and thanks to them `x == y` holds exactly if `x - y == 0`.

### Where the whole numbers end

With $n + 1$ digits one can write each whole number up to $2^{n+1}$. Behind it the step is 2, so the first one that is missing is $2^{n+1} + 1$: 16,777,217 for a `float`, about $9 \cdot 10^{15}$ for a `double`, and 2,049 for the 16 bits in which networks compute.

## Explanation

`encode` treats all cases with one line of arithmetic. The number of steps $q$ lies between $2^n$ and $2^{n+1}$ for a normal number, and below $2^n$ for a denormalized one. Adding it to $(E - 1) \cdot 2^n$ gives the right pattern in both cases, also if the rounding has reached $2^{n+1}$. Then $E$ grows by one, and $F$ is 0.

The usual mistake is to round before the smallest exponent is taken into account. A denormalized number has fewer digits, so its step is larger than $2^{e-n}$ would be. Rounding twice, first to $n$ digits and then to fewer, can give another result than rounding once.

Hardware does the same with integers and shifts. It keeps three more bits behind the last digit, and these are enough to know on which side of the middle a result lies.

Patterns that rise with the values are no accident. For positive floats, comparing them is comparing whole numbers, and the next larger float has the next pattern. `nextafter` works in this way.

## Afterwards

<details>
<summary>Which is the smallest positive whole number that is no float, and why?</summary>

16,777,217, which is $2^{24} + 1$. A `float` has 24 digits in base 2, the hidden one included, and this number needs 25.

</details>

<details>
<summary>What does the exponent field 0 mean?</summary>

There is no hidden 1, and the exponent is that of the field 1. These are 0 and the denormalized numbers, which fill the gap around 0 in equal steps.

</details>

<details>
<summary>What does "round to nearest, ties to even" do?</summary>

It takes the nearest number of the format. If the value lies exactly in the middle between two, it takes the one whose last bit is 0.

</details>
