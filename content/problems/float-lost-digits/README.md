---
name: float-lost-digits
title: Sixteen digits, and none of them right (cancellation)
tags: [floating point, numerics]
difficulty: Intermediate
---

## Statement

The equation $x^2 - 10^8 x + 1 = 0$ has a solution near $10^{-8}$. The formula from school, computed with 16 digits, gives $0.745 \cdot 10^{-8}$. Every single step was as exact as it can be, and still a quarter of the result is missing. The digits were lost in one subtraction of two nearly equal numbers. The cure is a different formula for the same number.

Write three functions that return a `float`, or a pair of them, with nearly all digits right.

- `roots(a, b, c)` returns the two real solutions of $a x^2 + b x + c = 0$, the smaller one first.
- `rise(x)` returns $1 - \cos x$, also for tiny $x$.
- `area(a, b, c)` returns the area of a triangle with the sides $a, b, c$, also if it is as thin as a needle.

### Example

The formula from school against yours, for each of the three.

```python
import math
print((1e8 - math.sqrt(1e16 - 4)) / 2, roots(1, -1e8, 1)[0])
print(1 - math.cos(1e-8), rise(1e-8))
a, b, c = 100000.0, 99999.99999999979, 0.00000000029
s = (a + b + c) / 2
print(math.sqrt(max(0, s * (s - a) * (s - b) * (s - c))), area(a, b, c))
```

```text output
7.450580596923828e-09 1e-08
0.0 5.0000000000000005e-17
1.0392146110160454e-05 1.0319324782239775e-05
```

### Rules

- The relative error of each result is at most $10^{-14}$.
- In `roots`, $a$ is not 0, and there are always two different solutions, none of them 0. One is at least one and a half times as large as the other in absolute value, or they have different signs. No square is too large or too small for a `float`.
- In `rise`, $|x|$ is between $10^{-150}$ and 3.
- In `area`, the sides come in any order. They are exact as they are stored, and they form a real triangle: the two shorter ones together are longer than the longest.

### Hints

<details>
<summary>Hint 1: which of the two solutions is in danger?</summary>

In $-b \pm \sqrt{b^2 - 4ac}$, one sign adds two numbers of the same sign and the other one subtracts them. Compute the harmless one. What is the product of both solutions?

</details>

<details>
<summary>Hint 2: a square in place of a difference</summary>

The formula for the cosine of the double angle writes $1 - \cos x$ with $\sin \frac{x}{2}$.

</details>

<details>
<summary>Hint 3: which differences are harmless?</summary>

Sort the sides, $a \ge b \ge c$. In a needle, the difference $a - b$ of two stored numbers is computed without any error. Heron's formula $s - a$ first rounds a sum and then subtracts. Write its four factors with the sides themselves, and use $a - b$ as early as possible.

</details>

## Theory

### What a subtraction does to old errors

Let $x$ and $y$ be known with small relative errors: one has $x(1 + \delta)$ and $y(1 + \varepsilon)$, with $|\delta|, |\varepsilon| \le u$. The error of the difference is $x\delta - y\varepsilon$, and relative to the true difference it is at most

$$\frac{|x| + |y|}{|x - y|} \cdot u$$

If $x$ and $y$ agree in their first eight digits, the factor is about $10^8$. The subtraction itself is without error. It only brings to light that the last digits were wrong before. For a sum of two positive numbers the factor is 1, and for products and quotients the relative errors add up. So only one operation is dangerous: subtracting nearly equal numbers *that carry errors already*.

### Three ways around it

*The product of the solutions.* From $a(x - x_1)(x - x_2) = ax^2 + bx + c$ follows $x_1 x_2 = \frac{c}{a}$. So with $q = -\frac{1}{2}\left(b \pm \sqrt{b^2 - 4ac}\right)$, and the sign that makes the two parts add up, the solutions are $\frac{q}{a}$ and $\frac{c}{q}$.

*A formula without the difference.* $\cos x = 1 - 2 \sin^2 \frac{x}{2}$, so $1 - \cos x = 2 \sin^2 \frac{x}{2}$. There is only a product left.

*Subtract first.* For $b \le a \le 2b$, the difference $a - b$ of two stored numbers can be stored exactly. Written with the sides alone, and with exactly these brackets, Heron's formula becomes

$$\frac{1}{4} \sqrt{(a + (b + c))\,(c - (a - b))\,(c + (a - b))\,(a + (b - c))}$$

for $a \ge b \ge c$. William Kahan published it, with a proof that the result is right in nearly all digits for every triangle.

## Explanation

Two different things can go wrong, and it helps to keep them apart. A *problem* can be sensitive: if a small change of the input changes the answer a lot, no formula helps. A *formula* can be unstable: the answer is hardly sensitive, but some intermediate step is. The small solution of the equation above is not sensitive at all. A change of the coefficients in the last digit changes it in the last digit. So the fault is in the formula, and another formula cures it.

The needle shows the other side as well. Its area is a sensitive problem: if the sides are measured, and the last stored digit is wrong, the area is far off, and no formula can help. The rule says therefore that the sides are exact as they are stored.

Half of `rise(x)` has a name of its own, the haversine. Navigators had tables of it long before there were computers, because the formula with the cosine fails for [two places on the Earth](shape-sphere-triangle) that are close together.

## Afterwards

<details>
<summary>When does a subtraction lose digits?</summary>

If the two numbers are nearly equal and carry errors from before. The subtraction itself is exact, but the common digits vanish and the errors stay.

</details>

<details>
<summary>How do you compute both solutions of a quadratic equation without cancellation?</summary>

Compute the one in which −b and the root have the same sign. The other is c/a divided by it.

</details>

<details>
<summary>What is the difference between a sensitive problem and an unstable formula?</summary>

In a sensitive problem, a small change of the input changes the exact answer a lot, and no formula helps. An unstable formula loses digits although the problem is harmless, and another formula cures it.

</details>
