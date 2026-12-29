---
name: numbers-repeating-digits
title: Is 0.999… less than 1, and why has 0.1 no end in a computer? (repeating digits)
tags: [math, fractions, number systems]
difficulty: Intermediate
---

## Statement

One tenth is $0.1$, which is as short as a number can be. A computer writes in base 2, and there one tenth is $0.0001100110011\dots$ without end. So it cuts it off, and `0.1 + 0.2` is not `0.3`. On the other hand, digits that go on forever can be a number as plain as 1.

The digits of a fraction either end or repeat. So two short lists say everything: the digits before the repetition, and those that repeat. In base 10, $\frac{1}{6} = 0.1666\dots$ is `([1], [6])` and $\frac{1}{4} = 0.25$ is `([2, 5], [])`. Write two functions.

- `digits(p, q, base=10)` returns these two lists for $\frac{p}{q}$ with $0 \le p < q$.
- `fraction(start, cycle, base=10)` returns the exact number that two such lists stand for, as a `Fraction`. With $s$ digits in `start`, $c$ digits in `cycle`, and $d_1 d_2 \dots$ for the digits after the point, the number is

$$\sum_{i=1}^{\infty} \frac{d_i}{\text{base}^{\,i}}$$

### Example

One tenth in base 10 and in base 2. Then two lists that are the same number, and the length of the repetition for $\frac{1}{97}$.

```python
print(digits(1, 6), digits(1, 7))
print(digits(1, 10), digits(1, 10, base=2))
print(fraction([], [9]), fraction([4], [9]), fraction([5], []))
print(fraction([0], [0, 0, 1, 1], base=2))
print(len(digits(1, 97)[1]))
```

```text output
([1], [6]) ([], [1, 4, 2, 8, 5, 7])
([1], []) ([0], [0, 0, 1, 1])
1 1/2 1/2
1/10
96
```

### Rules

- `base` is 2 or more, and each digit is a whole number from 0 to `base - 1`. In base 16 a digit may be 15.
- Both lists of `digits` are as short as possible. If the digits end, `cycle` is empty and `start` does not end with 0. For $p = 0$ both lists are empty.
- $\frac{p}{q}$ need not be in lowest terms: `digits(2, 12)` is `digits(1, 6)`.
- `digits` never returns a cycle of nothing but the highest digit, such as `[9]`. `fraction` takes it and gives the right number.
- `fraction` also takes lists that are longer than necessary, and lists in which `cycle` is empty.
- No floats.

### Hints

<details>
<summary>Hint 1: long division</summary>

Multiply the remainder by the base and divide by $q$. The whole part is the next digit, and what is left is the next remainder. When do you know that everything from here on has been there before?

</details>

<details>
<summary>Hint 2: remember where</summary>

A dictionary from each remainder to the position at which it appeared answers both questions: whether it was there, and where the repetition begins.

</details>

<details>
<summary>Hint 3: from the repetition to a number</summary>

Let $x = 0.\overline{142857}$. What is $1{,}000{,}000 \cdot x - x$? The part behind the point cancels. In general, one multiplies by the base to the power of the length of the cycle.

</details>

## Theory

### Why the digits repeat

In long division, the next digit and the next remainder depend on the present remainder alone. There are only $q$ remainders. If 0 comes, the digits end. Otherwise one of the $q - 1$ others must come back after at most $q - 1$ steps, and from then on everything repeats. So the cycle of $\frac{p}{q}$ has at most $q - 1$ digits. $\frac{1}{97}$ has the most that is possible, 96.

### When the digits end

They end after $s$ places if $\frac{p}{q} \cdot b^s$ is a whole number for the base $b$. In lowest terms this means that $q$ divides $b^s$, so all prime factors of $q$ are factors of $b$. In base 10 these are 2 and 5. In base 2 it is only 2, and $10 = 2 \cdot 5$ has a 5.

### The value of a cycle

Let $C$ be the cycle read as a whole number. With $x = 0.\overline{C}$, moving the point by $c$ places gives $b^c x = C + x$. So

$$x = \frac{C}{b^c - 1}$$

For the cycle 9 this is $\frac{9}{9} = 1$. $0.999\dots$ is not a number a little below 1. It is another way to write 1, as $0.4999\dots$ is another way to write $0.5$. If they were different, some number would lie between them, and there is no digit left that it could have.

## Explanation

The positions are what makes `digits` short: the list is cut where the repeated remainder appeared for the first time. Whoever looks for a repetition among the *digits* goes wrong with $\frac{1}{28} = 0.03\overline{571428}$ or stops too early at $0.11$, since equal digits do not mean equal remainders.

`fraction` reads both lists as whole numbers. The start is shifted by $b^s$, and the cycle is divided by $b^s (b^c - 1)$. Everything is exact, because nothing is ever rounded.

A `float` has 53 binary digits. What is stored for one tenth is a fraction with the denominator $2^{55}$, slightly larger than 0.1. For money one computes in cents, as whole numbers, or uses `decimal`, in which the fractions that people write in shops have an end.

## Afterwards

<details>
<summary>Why does 0.1 have no exact value in binary floating point?</summary>

The digits of a fraction end only if all prime factors of its denominator divide the base. 10 contains a 5, and the base 2 does not.

</details>

<details>
<summary>Why do the digits of every fraction repeat?</summary>

In long division each step depends only on the remainder, and there are at most q of them. As soon as one comes back, everything after it does too.

</details>

<details>
<summary>What is 0.999…, and how do you show it?</summary>

It is 1. For x = 0.999… we have 10x = 9 + x, so 9x = 9.

</details>
