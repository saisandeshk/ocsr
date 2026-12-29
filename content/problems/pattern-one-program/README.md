---
name: pattern-one-program
title: One program for powers, long texts and shortest paths (repeated doubling)
tags: [math, abstraction, algorithms]
difficulty: Intermediate
---

## Statement

$3 \cdot 3 \cdot 3 \cdot 3 \cdot 3$ is a power. `"ab" + "ab" + "ab"` is a long text. The cheapest way through three roads is a sum of three roads, with the best stop in between. These have one thing in common: something is combined with itself, again and again. If you write the program for that once, you have it for all of them.

Let $\circ$ be any operation for which the brackets do not matter, $(x \circ y) \circ z = x \circ (y \circ z)$. Then $x^{\circ n} = x \circ x \circ \dots \circ x$, with $n$ times $x$, needs far fewer than $n - 1$ steps. Two halves of the same length are equal, so one half is enough.

Write two functions.

- `repeat(combine, x, n)` returns $x^{\circ n}$ for a whole number $n \ge 1$, where `combine(a, b)` is $a \circ b$. It calls `combine` at most $2 \log_2 n$ times.
- `cheapest(roads, steps)`: `roads` is a list of $m$ rows with $m$ numbers each, `roads[i][j]` is the price of the road from place `i` to place `j`, and `math.inf` if there is none. Return a list of the same shape with the lowest price of a trip from `i` to `j` on *exactly* `steps` roads. For two trips $A$ and $B$, one after the other, the price is

$$(A \circ B)_{ij} = \min_k \left( A_{ik} + B_{kj} \right)$$

### Example

The same function gives a power, a text, and a power modulo 1000 with a huge exponent. Then three places in a circle and a road back.

```python
import math
from operator import add, mul
print(repeat(mul, 3, 5), repeat(add, "ab", 3))
print(repeat(lambda a, b: a * b % 1000, 7, 10**18 + 1))
roads = [[math.inf, 1, math.inf], [math.inf, math.inf, 1], [1, 5, math.inf]]
for steps in (1, 2, 5):
    print(steps, cheapest(roads, steps))
```

```text output
243 ababab
7
1 [[inf, 1, inf], [inf, inf, 1], [1, 5, inf]]
2 [[inf, inf, 2], [2, 6, inf], [inf, 2, 6]]
5 [[9, 13, 5], [5, 9, 13], [13, 5, 9]]
```

### Rules

- `repeat(combine, x, 1)` is `x`, and `combine` is not called for it.
- `repeat` knows nothing about `combine`. It may not assume that there is a neutral element like 1 or 0, and it uses no `*` or `**` on `x`.
- A trip may use a road several times. `roads[i][i]` is a road from a place to itself, if there is one.
- `cheapest` calls `repeat`. `steps` is 1 or more and may be as large as $10^{18}$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from the half to the whole</summary>

If you have $x^{\circ 6}$, how many steps are left to $x^{\circ 12}$, and how many to $x^{\circ 13}$?

</details>

<details>
<summary>Hint 2: the binary digits</summary>

$13 = 8 + 4 + 1$, so $x^{\circ 13} = x^{\circ 8} \circ x^{\circ 4} \circ x$. The parts come from doubling, one after the other. Which of them do you need? `n % 2` and `n // 2` tell you.

</details>

<details>
<summary>Hint 3: no neutral element</summary>

A result that begins with 1 works for products only. Begin with nothing at all, for example with `None`, and let the first part that you need be the result. Or call the function itself with half of `n`.

</details>

## Theory

### Which laws are used, and which not

$x^{\circ 13}$ is written as a row of thirteen $x$. The program puts the brackets in its own way, and that is allowed because of $(x \circ y) \circ z = x \circ (y \circ z)$. This law is called *associative*, and it is all that is needed.

What about the order? The program may compute $x^{\circ 1} \circ x^{\circ 4}$ or $x^{\circ 4} \circ x^{\circ 1}$. Both are a row of five $x$, so they are the same, even if $a \circ b$ and $b \circ a$ differ in general. For texts and for matrices they do.

For the trips, the law holds because both sides are the lowest price of three trips in a row, over all pairs of stops in between.

### How many steps

A number $n$ has $\lfloor \log_2 n \rfloor + 1$ binary digits. One doubling leads from each digit to the next, and each digit 1 except one costs another step. For $n = 10^{18}$ these are at most 118 steps in place of $10^{18}$.

## Explanation

The shortest solution is the recursive one: half of `n`, combined with itself, and once more with `x` if `n` is odd. It never needs a neutral element, because it ends at 1.

`repeat(sub, x, n)` returns a number as well, and it means nothing. Subtraction is not associative, so $x - x - x$ depends on the brackets, and the program chooses others than you would. The function cannot notice that. The law is a promise of whoever calls it.

A set with an associative operation is called a *semigroup*. That word is worth its place: whatever one proves or programs for semigroups holds for numbers, texts, matrices, permutations and functions at once. Python's `pow(a, n, m)` works in this way. So does the public key of a wallet, where the points of a curve are added $n$ times, with an $n$ of 256 bits.

## Afterwards

<details>
<summary>How do you compute x¹⁰⁰⁰ with 14 multiplications?</summary>

Square again and again: x², x⁴, x⁸ and so on. Up to x⁵¹² these are 9 multiplications. Then multiply those six whose exponents add up to 1000, which its binary digits tell.

</details>

<details>
<summary>Which law does repeated doubling need, and which one does it not need?</summary>

The brackets must not matter (associative). The two sides may not be exchangeable, as with matrices, and it works all the same.

</details>

<details>
<summary>What does a matrix product compute if you replace the sum by the minimum and the product by the sum?</summary>

The lowest price of two trips in a row. Powers of the matrix give the cheapest trips with that number of roads.

</details>
