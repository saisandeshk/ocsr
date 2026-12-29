---
name: functions-loan
title: A loan of 360 months is one function (composition)
tags: [functions, composition, exact arithmetic]
difficulty: Intermediate
---

## Statement

A loan changes in the same way every month: interest is added, then you pay. After 30 years that has happened 360 times. The bank does not go through all these months to tell you the monthly payment. It uses the fact that all months together are again a function of the same simple kind.

A function $x \mapsto a x + b$ is stored as the pair `(a, b)`. One month of a loan is such a function of the debt $x$: with the monthly interest $r$ and the payment $m$, the new debt is $(1 + r)\,x - m$, which is the pair `(1 + r, -m)`. Write three functions.

- `compose(f, g)` returns the pair for "first `g`, then `f`".
- `repeat(f, n)` returns the pair for `f`, applied `n` times.
- `payment(debt, rate, months)` returns the monthly payment with which the debt is exactly 0 after so many months. `rate` is the interest for one month.

### Example

First "double, then add 3" and "add 3, then double", which differ. Then 200 000 for 30 years, with 4% a year, which is $\frac{4}{1200}$ a month.

```python
from fractions import Fraction
double, add = (2, 0), (1, 3)
print(compose(add, double), compose(double, add), repeat((2, 1), 10))
rate = Fraction(4, 1200)
m = payment(200_000, rate, 360)
print(round(float(m), 2), round(float(360 * m - 200_000), 2))
a, b = repeat((1 + rate, -m), 120)
print(round(float(a * 200_000 + b), 2))
```

```text output
(2, 3) (2, 6) (1024, 1023)
954.83 143739.01
157567.92
```

### Rules

- All numbers are `int` or `Fraction`, and the results are exact. No floats.
- `repeat(f, 0)` is the function that changes nothing. `n` can be as large as $10^{15}$, so no loop over all `n` steps. In these tests $a$ is 1, 0 or $-1$, so that the numbers stay small.
- `rate` is 0 or more, `months` is 1 or more. If the rate is 0, the payment is the debt divided by the months.

### Hints

<details>
<summary>Hint 1: put one into the other</summary>

Write $f(x) = ax + b$ and $g(x) = cx + d$. What is $f(g(x))$, sorted by $x$?

</details>

<details>
<summary>Hint 2: fast repetition</summary>

If you know the function for 180 months, how do you get the one for 360? And for 361?

</details>

<details>
<summary>Hint 3: an unknown payment</summary>

How does the debt after all months depend on $m$? Find it first for $m = 1$ and a debt of 0. What changes if $m$ is ten times as large?

</details>

## Theory

### Functions of this kind stay among themselves

With $f(x) = ax + b$ and $g(x) = cx + d$,

$$f(g(x)) = a(cx + d) + b = (ac)\,x + (ad + b)$$

This is again a function $x \mapsto (\dots) x + (\dots)$. The slopes are multiplied, and the order matters only for the second number. Composition does not care about brackets: $(f \circ g) \circ h$ and $f \circ (g \circ h)$ both mean "first $h$, then $g$, then $f$". Therefore one may group the 360 months as one likes, for example into two halves that are equal. So $f^{2n} = (f^n) \circ (f^n)$, and for $10^{15}$ repetitions, 50 doublings are enough.

### The payment

With a payment of 1, all months together are a pair $(A, B)$: the debt $x$ becomes $Ax + B$, where $B$ is negative. The second number is a sum in which each payment appears once, multiplied by its interest. So with the payment $m$ in place of 1 it is $mB$, and

$$A \cdot \text{debt} + m B = 0, \qquad m = -\frac{A \cdot \text{debt}}{B}$$

If one works out $A = (1 + r)^n$ and $B = -\frac{(1 + r)^n - 1}{r}$ with the geometric sum, this is the formula that is printed in books. It divides by $r$, and fails for $r = 0$. The composition has no such gap.

## Explanation

`repeat` works like a fast power: `result` collects the factors, and `f` is composed with itself in each round. It needs nothing from `f` but that composition has no brackets, so the same program computes powers of numbers, of matrices and of permutations.

After 10 of the 30 years in the example, 157 568 of the 200 000 are still to be paid, although a third of all payments has been made. In the beginning, most of each payment is interest. The interest on 200 000 is 667 in the first month, and the payment is 955.

Exact fractions with 360 months have numerators with more than a thousand digits. That is no problem for a program, and the final debt is exactly 0. A real bank rounds each month to cents, and the last payment is a little different.

A pair $(a, b)$ behaves like the matrix $\begin{pmatrix} a & b \\ 0 & 1 \end{pmatrix}$, and composing is multiplying. Graphics cards move and turn millions of points in this way: many steps are first composed to one.

## Afterwards

<details>
<summary>What is the composition of x ↦ ax + b after x ↦ cx + d?</summary>

It is x ↦ acx + ad + b. The slopes are multiplied.

</details>

<details>
<summary>How many compositions does it take to apply a function a million times?</summary>

About 20 to 40. In each round the function is composed with itself, which doubles the number of repetitions.

</details>

<details>
<summary>Does the order matter in a composition?</summary>

In general yes: doubling and then adding 3 is not the same as adding 3 and then doubling. Where the brackets are does not matter.

</details>
