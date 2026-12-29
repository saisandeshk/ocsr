---
name: complex-cubic-detour
title: A whole number, found on a way through impossible ones (Cardano's formula)
tags: [complex numbers, polynomials, algebra]
difficulty: Advanced
---

## Statement

Nobody accepted square roots of negative numbers because of $x^2 = -1$. One could say that this equation has no solution, and that was that. What changed the matter was $x^3 = 15x + 4$. It has the solution 4, as anyone can check, but the formula for such equations leads to $\sqrt{-121}$ on the way. Rafael Bombelli dared to go on computing, and in 1572 he arrived at 4.

You do the same for every equation

$$x^3 = p\,x + q$$

with real numbers $p$ and $q$. Look for the solution as a sum $x = u + v$ with $3uv = p$. Then $u^3$ is one of the two numbers

$$\frac q2 \pm \sqrt{\frac{q^2}{4} - \frac{p^3}{27}}$$

Write two functions.

- `roots(p, q)` returns a list of all three solutions, as complex numbers.
- `real_roots(p, q)` returns a sorted list of the real solutions, as floats. It has one or three entries.

### Example

Bombelli's equation. Then one that has only one real solution, $x^3 = -6x + 20$, which Cardano solved in his book of 1545.

```python
print([round(x, 9) for x in real_roots(15, 4)])
print([round(x, 9) for x in real_roots(-6, 20)])
for x in sorted(roots(-6, 20), key=lambda x: x.imag):
    print(f"{x:.6f}")
```

```text output
[-3.732050808, -0.267949192, 4.0]
[2.0]
-1.000000-3.000000j
2.000000+0.000000j
-1.000000+3.000000j
```

### Rules

- The order of `roots` does not matter. A solution that appears twice is listed twice.
- `real_roots` is called only for equations with three different solutions.
- $p$ and $q$ may be 0 or negative. If both are 0, `roots` returns three zeros.
- An error of $10^{-9}$ times the size of the largest solution is allowed, or $10^{-9}$ if that is larger.
- `cmath` is allowed. Do not use a solver such as `numpy.roots`.

### Hints

<details>
<summary>Hint 1: three cube roots</summary>

`z ** (1 / 3)` is one cube root of $z$. The other two are this one, multiplied by the numbers whose cube is 1. Which are these? They stand on the circle, a third of a turn apart.

</details>

<details>
<summary>Hint 2: u and v belong together</summary>

There are three choices for $u$ and three for $v$, but only three of the nine sums are right. Which equation connects the two?

</details>

<details>
<summary>Hint 3: plus or minus?</summary>

Both signs lead to the same three solutions. But one of the two numbers can be close to 0, or 0 itself, and then dividing by $u$ goes wrong. Take the larger one.

</details>

## Theory

### Where the formula comes from

Put $x = u + v$ into $x^3$:

$$(u + v)^3 = u^3 + v^3 + 3uv\,(u + v)$$

This is $p\,x + q$ if $3uv = p$ and $u^3 + v^3 = q$. So the sum of the two numbers $u^3$ and $v^3$ is $q$, and their product is $\left(\frac p3\right)^3$. Two numbers with a known sum and a known product are the solutions of a quadratic equation, here

$$t^2 - q\,t + \frac{p^3}{27} = 0$$

and this gives the formula from above.

For $p = 15$, $q = 4$ it says $u^3 = 2 + \sqrt{-121} = 2 + 11i$. Bombelli saw that $(2 + i)^3 = 8 + 12i - 6 - i = 2 + 11i$. So $u = 2 + i$, $v = \frac{5}{u} = 2 - i$, and $u + v = 4$.

### When is the detour needed?

Let $D = \frac{q^2}{4} - \frac{p^3}{27}$. If $D > 0$, all is real: $u$ and $v$ are two different real numbers, and $u + v$ is a real solution. The other two are $\omega u + \bar\omega v$ and $\bar\omega u + \omega v$ with $\omega = -\frac12 + \frac{\sqrt 3}{2} i$, and their imaginary parts are not 0.

If $D < 0$, then $v$ is the conjugate of $u$, for each of the three choices. A number and its conjugate have a real sum. So all three solutions are real, exactly when the formula needs numbers that are not. In 1843 it was proved that there is no way around it: with real roots alone, one cannot write down the solutions of such an equation if none of them is a fraction.

## Explanation

The program computes the root of $D$ with `cmath.sqrt`, so it needs no case for the sign. Then it takes the larger of the two values for $u^3$. For $x^3 = -6x + 20$ they are 20.39 and $-0.39$. For $p = 0$ the smaller one is 0, and $\frac{p}{3u}$ would not exist.

`real_roots` decides by the sign of $D$, not by looking at the imaginary parts. Rounding leaves tiny imaginary parts everywhere, and any limit such as $10^{-9}$ would be wrong for some equation.

Every cubic equation can be brought into the form $x^3 = px + q$: in $x^3 + ax^2 + bx + c = 0$ put $x - \frac a3$ in place of $x$, and the square vanishes. For degree four there is also a formula. For degree five there is none, and Niels Henrik Abel proved it in 1824. Programs that find the roots of any polynomial approach them step by step.

## Afterwards

<details>
<summary>Which equation made complex numbers necessary, and why not x² = −1?</summary>

The cubic ones, such as x³ = 15x + 4. They have real solutions, and the formula reaches them only by way of roots of negative numbers. For x² = −1 one can say that there is no solution.

</details>

<details>
<summary>How many cube roots has a complex number that is not 0, and how do they lie?</summary>

Three, on a circle around 0, a third of a turn apart.

</details>

<details>
<summary>Why is the sum of a number and its conjugate real?</summary>

(a + bi) + (a − bi) = 2a. The imaginary parts cancel.

</details>
