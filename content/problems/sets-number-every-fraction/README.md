---
name: sets-number-every-fraction
title: Which fraction has the number 1,000,000? (counting the fractions)
tags: [math, infinity, fractions]
difficulty: Intermediate
---

## Statement

Between any two fractions lie infinitely many others. All the same, there are not more of them than whole numbers: one can give a number to each, so that no fraction is left out and none gets two. The usual way walks through a table in zigzag and skips what was there before, so to find the millionth one you have to visit all others first. There is a way without skipping, in which you can compute the number of a fraction, and the fraction for a number, directly.

Begin with $\frac{1}{1}$. Each fraction $\frac{a}{b}$ has two children:

$$\text{left: } \frac{a}{a + b} \qquad \text{right: } \frac{a + b}{b}$$

$\frac11$ has the number 1. The left child of the fraction with number $n$ has the number $2n$, and the right one $2n + 1$. So the first ones are

$$\tfrac{1}{1},\quad \tfrac{1}{2}, \tfrac{2}{1},\quad \tfrac{1}{3}, \tfrac{3}{2}, \tfrac{2}{3}, \tfrac{3}{1},\quad \tfrac{1}{4}, \tfrac{4}{3}, \dots$$

Write two functions.

- `fraction(n)` returns the fraction with the number $n \ge 1$, as a `Fraction`.
- `number(q)` returns the number of a positive fraction `q`.

### Example

The first fractions, the millionth, and the numbers of two that you know. The last line goes there and back with a number of 40 digits.

```python
print(*[fraction(n) for n in range(1, 12)])
print(fraction(1_000_000), number(Fraction(3, 4)), number(Fraction(22, 7)))
print(number(fraction(10**40 + 7)) == 10**40 + 7)
```

```text output
1 1/2 2 1/3 3/2 2/3 3 1/4 4/3 3/5 5/2
191/1287 14 519
True
```

### Rules

- $n$ is 1 or more, and $q$ is larger than 0. `q` is a `Fraction` or a whole number.
- `number(fraction(n))` is `n` for every `n`, and `fraction(number(q))` is `q`.
- `n` may have a thousand binary digits. No loop may run through all numbers up to $n$, and no recursion may be a thousand calls deep.
- A numerator may be as large as 100,000, with a denominator of 1: `number(Fraction(100_000))` has 100,000 binary digits.

### Hints

<details>
<summary>Hint 1: the way down</summary>

$n = 13$ has the parent $6$, and that one the parent 3, then 1. So from 1 one goes right, left, right. Where do these steps stand in the binary form of 13?

</details>

<details>
<summary>Hint 2: the way up</summary>

Is $\frac{3}{8}$ a left child or a right one? Compare the top and the bottom. What are the top and the bottom of its parent?

</details>

<details>
<summary>Hint 3: which digit comes last</summary>

On the way up, the first step that you see is the lowest binary digit of the number. The 1 at the root is the highest one. Put the digits together at the end. If you add powers of two to a large number at each step, 100,000 steps get slow.

</details>

## Theory

### Every fraction occurs, and only once

Go up from any fraction $\frac{a}{b}$ in lowest terms. If $a < b$, it can only be a left child, since a right one has a larger top than bottom. Its parent is $\frac{a}{b - a}$. If $a > b$, it can only be a right child, with the parent $\frac{a - b}{b}$. If $a = b$, it is $\frac{1}{1}$.

So each fraction has *exactly one* parent, still positive and still in lowest terms, since whatever divides two of the numbers $a$, $b$, $b - a$ divides all three. The sum of top and bottom gets smaller with each step, so one arrives at $\frac11$. Read backward, this is a way from $\frac11$ down to $\frac{a}{b}$, and there is no other one.

This way up is Euclid's algorithm, in its oldest form: subtract the smaller number from the larger one until both are equal.

### What this says about size

The two functions match the whole numbers $1, 2, 3, \dots$ with the positive fractions, one to one. In this sense the two sets have the same size, although the first is a part of the second. With $0$ and the negative fractions it works as well: one can put them in between, one after the other.

For the real numbers it does not work. For every numbered list of them there is one that differs from the first in its first digit, from the second in its second digit, and so on. It is not on the list.

## Explanation

The number of a fraction is its *way*, written in binary: 0 for left and 1 for right, behind a leading 1. So `fraction` reads the digits of $n$ from the second one on, and `number` writes them down from behind.

To collect the digits as text and to convert them once at the end is faster than to build a number with 100,000 digits step by step, where each step copies the whole number.

The tree was described by Neil Calkin and Herbert Wilf in 2000. It has a surprise in it: read row by row, the bottom of each fraction is the top of the next one, as you can see in the example. So all fractions are contained in one sequence, $1, 1, 2, 1, 3, 2, 3, 1, 4, \dots$, and there is a formula for the next fraction that needs neither the tree nor the number: $x \mapsto \frac{1}{2 \lfloor x \rfloor - x + 1}$.

Databases use the same principle when they store a path in a tree as one number. The parent is the number divided by two, as in a heap.

## Afterwards

<details>
<summary>What does it mean that there are as many fractions as whole numbers?</summary>

The two can be matched one to one: every fraction gets exactly one number, and every number belongs to exactly one fraction.

</details>

<details>
<summary>In the tree in which a/b has the children a/(a+b) and (a+b)/b: how do you find the parent of 3/8?</summary>

3 is smaller than 8, so it is a left child, and the parent is 3/5. Going up is subtracting the smaller from the larger.

</details>

<details>
<summary>Why can the real numbers not be numbered?</summary>

For any list one can write down a number that differs from the k-th entry in its k-th digit. So it is not on the list.

</details>
