---
name: integral-by-parts
title: Integration by parts until nothing is left (polynomials times eˣ or sine)
tags: [integrals, polynomials, exact arithmetic]
difficulty: Intermediate
---

## Statement

$\int x^5 e^{2x}\,dx$ takes five rounds of integration by parts and half a page, with a sign to get wrong in each round. A program does it in one line, exactly, for every polynomial. In each round the polynomial loses one degree, and after the last one nothing is left.

A polynomial $c_0 + c_1 x + c_2 x^2 + \dots$ is the list of its coefficients. Write three functions.

- `times_exp(p, a)` returns the coefficients of the polynomial $q$ with

$$\int p(x)\, e^{ax}\,dx = q(x)\, e^{ax}$$

- `times_sine(p, w)` returns two polynomials $(u, v)$ with

$$\int p(x) \sin(wx)\,dx = u(x) \cos(wx) + v(x) \sin(wx)$$

- `area_to_infinity(p)` returns the area under $p(x)\, e^{-x}$ from 0 to infinity.

### Example

$\int x^2 e^x\,dx = (x^2 - 2x + 2)\,e^x$. Then the integral from the beginning. The areas under $x^n e^{-x}$ are numbers that you know.

```python
print(*times_exp([0, 0, 1], 1))
print(*times_exp([0, 0, 0, 0, 0, 1], 2))
u, v = times_sine([0, 0, 1], 1)
print([str(c) for c in u], [str(c) for c in v])
print([int(area_to_infinity([0] * n + [1])) for n in range(8)])
```

```text output
2 -2 1
-15/8 15/4 -15/4 5/2 -5/4 1/2
['2', '0', '-1'] ['0', '2', '0']
[1, 1, 2, 6, 24, 120, 720, 5040]
```

### Rules

- Coefficients, $a$ and $w$ are `int` or `Fraction`, and so are all results. $a$ and $w$ are not 0, and may be negative.
- $q$, $u$ and $v$ are lists of the same length as $p$, with zeros where needed. There is no constant $+\,C$ to add.
- The list has at least one entry, and the degree is at most 50.

### Hints

<details>
<summary>Hint 1: one round</summary>

$\int p\, e^{ax} dx = p\,\frac{e^{ax}}{a} - \int p'\, \frac{e^{ax}}{a} dx$. What is under the last integral has the same form as before. So what can `times_exp` do with it?

</details>

<details>
<summary>Hint 2: for the sine, two rounds</summary>

After one round there is a cosine under the integral, and after two rounds a sine again. Which polynomial stands next to it then?

</details>

<details>
<summary>Hint 3: the area</summary>

This is the case $a = -1$. What is $q(x)\,e^{-x}$ for very large $x$, and what is it for $x = 0$?

</details>

## Theory

### The product rule, read backward

From $(fg)' = f'g + fg'$ follows $\int f g'\,dx = fg - \int f' g\,dx$. With $f = p$ and $g = \frac{e^{ax}}{a}$, the derivative falls on the polynomial. Repeating it gives

$$q = \frac{p}{a} - \frac{p'}{a^2} + \frac{p''}{a^3} - \dots$$

The sum ends by itself, because a polynomial of degree $n$ has no derivative left after $n + 1$ rounds. You can check the result without any integral: $(q\,e^{ax})' = (q' + aq)\,e^{ax}$, so $q' + aq$ has to be $p$.

For the sine, two rounds give

$$\int p \sin(wx)\,dx = -\frac{p}{w} \cos(wx) + \frac{p'}{w^2} \sin(wx) - \frac{1}{w^2} \int p'' \sin(wx)\,dx$$

### Why the factorials appear

Let $a = -1$ and $p = x^n$. For large $x$, $e^{-x}$ is smaller than every power, so $q(x)\,e^{-x}$ tends to 0. The area is $0 - q(0)$. In $q = -(p + p' + p'' + \dots)$, the only term that is not 0 at $x = 0$ is the $n$-th derivative of $x^n$, which is $n!$. So

$$\int_0^\infty x^n e^{-x}\,dx = n!$$

This integral also has a value for $n = \frac12$. In this way Euler found a factorial for numbers that are not whole.

## Explanation

The recursion follows the hint word for word: `times_exp(p, a)` calls itself with $p'$. The empty polynomial ends it.

For `times_sine` there is a second way. A sine is made of $e^{iwx}$, and `times_exp` works for complex $a$ as well. Real and imaginary part of the result are $u$ and $v$, up to signs. Here one would lose exactness, as Python's complex numbers are floats.

Not every integral can be done like this. $\int e^{-x^2} dx$ and $\int \frac{\sin x}{x}\,dx$ have no formula with the usual functions at all, and Joseph Liouville proved in the 1830s how one can recognize such cases. Robert Risch made a complete method out of it in 1969. Computer algebra systems use parts of it.

## Afterwards

<details>
<summary>What is the rule of integration by parts?</summary>

∫ f g′ dx = f g − ∫ f′ g dx. It is the product rule, read backward.

</details>

<details>
<summary>What is the area under xⁿ e⁻ˣ from 0 to infinity?</summary>

It is n!.

</details>

<details>
<summary>How do you check an antiderivative?</summary>

Take its derivative. That is always possible by fixed rules, unlike finding the integral.

</details>
