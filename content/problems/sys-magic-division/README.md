---
name: sys-magic-division
title: Divide by 10 with a product and a shift (magic numbers)
tags: [integers, compilers, machine code]
difficulty: Advanced
---

## Statement

Look for `x / 10` in the machine code of a program, and you find no division. You find a product with 1,717,986,919 and a shift. A division takes a processor several times as long as a product. If the divisor $d$ is known when the program is compiled, the compiler replaces it:

$$\left\lfloor \frac{x}{d} \right\rfloor = \left\lfloor \frac{x \cdot m}{2^s} \right\rfloor \qquad \text{with} \quad m = \left\lceil \frac{2^s}{d} \right\rceil$$

The factor $m / 2^s$ is a little larger than $1/d$, or equal to it. If $s$ is large enough, the error is too small to change any quotient up to a given limit. Rounding down hides the rest.

Write three functions.

- `magic(d, limit)` returns the pair `(m, s)` with the smallest shift $s \ge 0$ for which the formula is right for every whole number $x$ from 0 to `limit`.
- `divide(x, m, s)` returns the quotient as C computes it, cut off toward zero, for an $x$ that may be negative. It uses no division, only a product, a shift and the sign.
- `divisor(m, s)` goes the other way, for whoever reads machine code: by which number does this pair divide?

### Example

```python
m, s = magic(10, 2**31 - 1)
print(m, s, [divide(x, m, s) for x in (99, 100, -99, -100)])
print(magic(7, 2**31 - 1), magic(7, 2**32 - 1))
print(divisor(0x51EB851F, 37), divisor(0x10624DD3, 38))
```

```text output
1717986919 34 [9, 10, -9, -10]
(2454267027, 34) (4908534053, 35)
100 1000
```

For 7 and all numbers with 32 bits, $m$ itself needs 33 bits. The compiler has to work around that with a few more instructions.

### Rules

- $d$ is at least 1, and `limit` at least $d$. It may be as large as $2^{64}$, so trying all $x$ is no way.
- $m$ is always $\lceil 2^s / d \rceil$ for the $s$ that you return.
- `divide` gets a pair that is right up to $|x|$. `divide(-99, ...)` is `-9` for the divisor 10, and not `-10`.
- `divisor` gets a pair that `magic` returned for some $d$ and a limit of at least $d$, and returns this $d$.
- Use whole numbers only. A `float` has too few digits for this.

### Hints

<details>
<summary>Hint 1: how large is the error?</summary>

Let $e = m \cdot d - 2^s$, which lies between 0 and $d - 1$. Then $x \cdot m / 2^s = x / d + x \cdot e / (d \cdot 2^s)$. The first part is right, and the second one is what must not reach the next whole number.

</details>

<details>
<summary>Hint 2: which x is in the greatest danger?</summary>

One that lies directly below a multiple of $d$, because its distance to the next whole number is smallest: $1/d$. Among these, the largest one, because the error grows with $x$. So a single $x$ has to be checked for each $s$.

</details>

<details>
<summary>Hint 3: a shift rounds down</summary>

`>>` rounds a negative number toward minus infinity. How do you get a rounding toward zero from it?

</details>

## Theory

### One number decides

Write $x = q \cdot d + r$ with a remainder $r$ from 0 to $d - 1$. The result is right as long as

$$\frac{r}{d} + \frac{x \cdot e}{d \cdot 2^s} < 1 \iff x \cdot e < 2^s \cdot (d - r)$$

For $r = d - 1$ the right side is $2^s$, as small as it gets. Let $N$ be the largest number up to the limit with this remainder. If $N \cdot e < 2^s$ holds, it holds for all smaller ones with the same remainder. The few numbers above $N$ have a smaller remainder, and there the right side is at least twice as large. So

$$N \cdot e < 2^s \quad \text{with} \quad N = \left\lfloor \frac{\text{limit} + 1}{d} \right\rfloor \cdot d - 1$$

is all that has to be asked.

### There is always a solution

With $2^s \ge d \cdot \text{limit}$ the condition holds, because $e < d$ and $N \le \text{limit}$. So for numbers with $w$ bits, a shift of $w$ plus the bits of $d$ is always enough, and $m$ has at most $w + 1$ bits. That one bit too many is the trouble with 7.

## Explanation

`magic` tries one shift after the other, and stops at the first one that satisfies the condition. The errors do not fall evenly with $s$, but the first one that fits is by definition the smallest.

`divide` mirrors a negative number, and mirrors the result back. A compiler does it without a jump: it computes the product and the shift for the negative number directly and adds 1, since rounding down lies one below cutting off. That is the `sub` with `sarl $31` that one sees in the code. It is right for $-2^{31}$ too, which has no positive partner.

`gcc` prints `imulq $1717986919` and a shift by 34 for `x / 10` with an `int`. If you find such a constant in a binary, $2^s / m$ rounded up is the divisor. `0x51EB851F` with 37 is 100, which one meets wherever numbers are turned into decimal digits. The compiler does not always take the smallest shift. For `x / 3` it uses 32, though 31 is enough, because the upper half of a product with 64 bits is at hand for nothing.

The remainder comes after it: `x % 10` is `x - 10 * (x / 10)`, a product more. If the divisor is a variable, there is no way around the real division. It is worth it to compute $m$ and $s$ once if the same divisor is used very often, as in a hash table with a prime number of buckets.

## Afterwards

<details>
<summary>How does a compiler divide by a constant that is no power of 2?</summary>

It multiplies by $\lceil 2^s / d \rceil$ and shifts right by $s$. The factor is a little too large, and rounding down hides the error as long as $x$ is not too large.

</details>

<details>
<summary>Why is x / 4 not the same as x >> 2 for a negative int?</summary>

The shift rounds down, and `/` in C cuts off toward zero. For -1, the shift gives -1, and the division gives 0.

</details>
