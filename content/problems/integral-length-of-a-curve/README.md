---
name: integral-length-of-a-curve
title: Why the stairs never get as short as the ramp (the length of a curve)
tags: [integrals, geometry, numerics]
difficulty: Intermediate
---

## Statement

From the bottom to the top of a square, along two sides, the way has the length 2. Replace it by stairs with a thousand steps, each so small that nobody can tell the stairs from the diagonal. The way still has the length 2, and the diagonal has $\sqrt 2$. So it is not enough that a line comes close to a curve. For the length, its *direction* has to come close too.

A curve is a function that gets a time and returns a point, a tuple of two or more coordinates. The times from $a$ to $b$ are cut into $n$ equal parts, which gives $n + 1$ points on the curve. Write three functions.

- `chords(curve, a, b, n)` returns the length of the line that joins these points in a straight way.
- `stairs(curve, a, b, n)` returns the length of the stairs through these points: from one point to the next, one goes parallel to the axes, first along one and then along the others.
- `length(curve, a, b, n)` returns a much better value for the length of the curve. It combines the chords for $n$ and $2n$ parts such that the largest part of their errors cancels:

$$\frac{4 L_{2n} - L_n}{3}$$

### Example

A quarter of a circle with radius 1. Its length is $\frac{\pi}{2} = 1.5707963267948966$.

```python
from math import cos, pi, sin
quarter = lambda t: (cos(t), sin(t))
for n in (1, 10, 100, 1000):
    a, b, c = [f(quarter, 0, pi / 2, n) for f in (stairs, chords, length)]
    print(f"{n:5} {a:.6f} {b:.12f} {c:.12f}")
```

```text output
    1 2.000000 1.414213562373 1.569573785156
   10 2.000000 1.569181914557 1.570796202298
  100 2.000000 1.570780177742 1.570796326782
 1000 2.000000 1.570796165304 1.570796326795
```

### Rules

- $a < b$ and $n \ge 1$. The points of the curve have the same number of coordinates, from 2 to 4.
- `length` calls the curve at most $2n + 1$ times.
- Results are floats and are compared with a relative error of $10^{-9}$, where it is known what has to come out.
- The time may be any parameter. The length does not depend on how fast the curve is passed.

### Hints

<details>
<summary>Hint 1: the distance of two points</summary>

`math.dist` takes two points with any number of coordinates.

</details>

<details>
<summary>Hint 2: half of the points are there already</summary>

The points for $n$ parts are every second one of the points for $2n$ parts.

</details>

## Theory

### From chords to an integral

In a short time $h$ the curve moves by about $h \cdot (x'(t), y'(t))$. By Pythagoras, the chord has the length $h\,\sqrt{x'(t)^2 + y'(t)^2}$, which is the time multiplied by the speed. Adding this up over all parts gives a Riemann sum, and in the limit

$$L = \int_a^b \sqrt{x'(t)^2 + y'(t)^2}\;dt$$

A chord is never longer than the piece of the curve between its ends. So `chords` is always too small, and with more points it grows toward $L$.

### What the stairs measure

A step of the stairs has the length $|\Delta x| + |\Delta y|$, not $\sqrt{\Delta x^2 + \Delta y^2}$. In the limit the stairs give $\int |x'| + |y'|\,dt$, the length for somebody who can only move along the streets of a city. For the quarter circle this is 2, for every $n$.

The stairs do come close to the curve in every point. But they always run along the axes, and never in the direction of the curve. The length depends on the direction, that is, on the derivative. And two functions can be as close as one likes while their derivatives are far apart.

### Canceling the error

For a piece of a circle with radius $r$ and angle $\alpha$, the chord is $2r \sin\frac\alpha2 = r\alpha - \frac{r\alpha^3}{24} + \dots$. So each chord is too short by a number proportional to $\alpha^3$, and all $n$ together by a number proportional to $\frac{n}{n^3} = \frac{1}{n^2}$. A smooth curve is close to a circle in each small piece, and the same holds:

$$L_n = L - \frac{c}{n^2} + \dots, \qquad L_{2n} = L - \frac{c}{4n^2} + \dots$$

In $4L_{2n} - L_n$ the terms with $c$ cancel, and $3L$ remains. What is left of the error falls like $\frac{1}{n^4}$.

## Explanation

In the example, ten times as many chords give two more digits, and the combination gives four more. With $n = 1000$ it has reached the limit of floats. This trick is called Richardson extrapolation. It needs no formula for the curve, only the knowledge of how the error falls. In 1654, Christiaan Huygens used it on the polygons of Archimedes, and needed far fewer sides for the same digits of $\pi$.

At a corner, or where the curve stops and turns back, the error does not behave like this, and the combination is no better than the chords.

There are curves without a length. For the [snowflake](geometry-snowflake), the chords grow beyond every limit when one takes more points.

## Afterwards

<details>
<summary>How do you compute the length of a curve?</summary>

Integrate the speed over the time: ∫ √(x′² + y′²) dt.

</details>

<details>
<summary>Stairs with tiny steps lie as close to a diagonal as one wants. Why do they not get its length?</summary>

The length depends on the direction, and the stairs never run in the direction of the diagonal.

</details>

<details>
<summary>What does (4 L₂ₙ − Lₙ) / 3 achieve?</summary>

If the error falls like 1/n², its largest part cancels, and the rest falls much faster.

</details>
