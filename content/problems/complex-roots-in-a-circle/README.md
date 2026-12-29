---
name: complex-roots-in-a-circle
title: How many roots lie inside, seen from the edge alone (the argument principle)
tags: [complex numbers, polynomials, topology]
difficulty: Advanced
---

## Statement

Every polynomial of degree $n$ has $n$ roots in the complex plane. The reason can be watched. Let $z$ walk once around a circle and look at $f(z)$, which walks around too. As often as $f(z)$ goes around 0, so many roots lie inside of the circle. You find out what is inside without ever going in.

![A circle, and where the polynomial sends it](plot.svg)

A polynomial $c_0 + c_1 z + \dots + c_n z^n$ is the list of its coefficients, `[c0, c1, ..., cn]`, with $c_n \ne 0$. Write three functions.

- `laps(points)` gets the corners of a closed line, a list of complex numbers. It returns how often the line goes around 0: positive if counterclockwise, negative if clockwise. The last point is joined to the first one.
- `roots_inside(coefficients, center, radius)` returns the number of roots inside the circle. A double root counts twice.
- `radius_for_all(coefficients)` returns a radius such that the circle around 0 contains all roots.

### Example

The picture shows $f(z) = z^3 - 1.2z + 1$. Its roots are about $-1.39$ and $0.69 \pm 0.49i$.

```python
f = [1, -1.2, 0, 1]
for center, radius in [(0, 0.5), (0, 1), (0, 2), (1 + 1j, 0.8), (-1, 0.7)]:
    print(center, radius, roots_inside(f, center, radius))
print(laps([1, 1j, -1, -1j]), laps([1, -1j, -1, 1j]), laps([2, 3 + 1j, 4]))
```

```text output
0 0.5 0
0 1 2
0 2 3
(1+1j) 0.8 1
-1 0.7 1
1 -1 0
```

### Rules

- The degree is between 0 and 12, and the coefficients may be complex.
- No root lies closer to the circle than a hundredth of its radius. You decide how many points of the circle you look at. In all tests, floats are good enough to compute $f(z)$ at these points.
- In `laps`, no side of the line goes through 0. Seen from 0, each side covers less than half a turn. The list may have a single point.
- The results of `laps` and `roots_inside` are of the type `int`.
- `radius_for_all` returns at most $2 + 2\max_k \left|\frac{c_k}{c_n}\right|$. It is computed from the coefficients without looking for the roots.
- No solver from a library: `roots_inside` looks at the circle only.

### Hints

<details>
<summary>Hint 1: the angle of a step</summary>

You want the angle between two arrows, with its sign, between $-\pi$ and $\pi$. The angle of a quotient of two complex numbers is the difference of their angles. `cmath.phase` returns it.

</details>

<details>
<summary>Hint 2: how many points are enough?</summary>

From one point to the next, $f(z)$ has to turn by less than half a turn, or you count wrong. One root at the distance $d$ from the circle turns its factor $z - z_k$ by about $\frac{\text{step}}{d}$ at most. There are up to 12 factors.

</details>

<details>
<summary>Hint 3: far away</summary>

If $|z|$ is large, $c_n z^n$ is larger than all other terms together, and then the sum cannot be 0. How large is large enough? Compare with a geometric series.

</details>

## Theory

### Each root adds one lap

Write the polynomial as a product, $f(z) = c_n (z - z_1)(z - z_2) \cdots (z - z_n)$. When complex numbers are multiplied, their angles are added. So the angle of $f(z)$ is the sum of the angles of the arrows from the roots to $z$, plus a constant.

Let $z$ walk once around the circle. If $z_k$ lies inside, the arrow from $z_k$ to $z$ makes one full turn. If it lies outside, the arrow swings to and fro and comes back without a turn. So the number of laps of $f(z)$ is the number of roots inside.

### Why there has to be a root

For a very large circle, $c_n z^n$ decides. If $z$ goes around once, $z^n$ goes around $n$ times. Now let the circle shrink to a point. In the end $f(z)$ hardly moves, near $c_0$, and makes 0 laps (if $c_0 \ne 0$). The number of laps is a whole number, and a whole number cannot change gradually. It can only change at a moment when the line passes through 0. At that moment, $f(z) = 0$ for some $z$ on the circle: a root. This is the fundamental theorem of algebra.

### A circle for all roots

Let $M = \max_{k<n} \left|\frac{c_k}{c_n}\right|$ and $|z| > 1 + M$. Then the lower terms, divided by $c_n$, are together at most

$$M \left(1 + |z| + \dots + |z|^{n-1}\right) = M\, \frac{|z|^n - 1}{|z| - 1} < |z|^n$$

since $\frac{M}{|z| - 1} < 1$. They cannot cancel $z^n$, so there is no root out there. The bound is from Cauchy.

## Explanation

`laps` adds the small angles from point to point. The sum is a multiple of $2\pi$ up to rounding, so one may round. The angles may not be taken from the axis and subtracted, since then the jump from $\pi$ to $-\pi$ would have to be found and mended. Dividing first avoids this.

With 4096 points and a root at a hundredth of the radius, one step of the walk turns the factor by at most $\frac{2\pi}{4096} \cdot 100 = 0.15$. Twelve of them turn by 1.8 at most, which is less than $\pi$.

With this function one can find all roots of a polynomial for certain. Start with a circle for all, cover it with smaller ones, keep those that contain roots, and go on. Engineers use the same count for another question: whether a controller is stable, that is, whether a certain function has no root in the right half of the plane. That is Nyquist's criterion.

## Afterwards

<details>
<summary>How can one count the roots of a polynomial in a circle without computing them?</summary>

Let z walk around the circle, and count how often f(z) goes around 0.

</details>

<details>
<summary>Why has every polynomial of degree n ≥ 1 a root?</summary>

On a huge circle f(z) goes around 0 n times, on a tiny one not at all. In between, the line has to pass through 0.

</details>

<details>
<summary>How far from 0 can the roots of a polynomial lie?</summary>

At most 1 + M, where M is the largest of the ratios |cₖ / cₙ|.

</details>
