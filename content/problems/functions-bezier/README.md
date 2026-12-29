---
name: functions-bezier
title: The curves of every letter on this page (Bézier curves)
tags: [parametric curves, geometry, graphics]
difficulty: Intermediate
---

## Statement

The letters that you are reading are stored as a few points. Between them a pen moves along a curve, and its position at the time $t$ comes from nothing but going a fraction $t$ of the way from one point to another, again and again.

![Three rounds lead to one point of the curve](plot.svg)

The *control points* $P_0, \dots, P_n$ describe a curve. For a time $t$ between 0 and 1, replace each two neighbors $P, Q$ by the point $(1 - t) P + t\, Q$ between them. This gives one point fewer. Repeat it until a single point is left: it is the point of the curve at the time $t$. Write three functions.

- `point(control, t)` returns this point.
- `split(control, t)` cuts the curve at the time $t$ and returns the control points of the two parts, `(left, right)`. Each part has as many control points as the whole.
- `polyline(control, tolerance)` returns a list of points on the curve, from its beginning to its end. If one joins them by straight lines, no point of the curve is farther from these lines than the tolerance.

### Example

A curve with four control points, as in the picture. Its middle, the two halves, and how many points are enough to draw it more and more exactly.

```python
from fractions import Fraction
curve = [(0, 0), (1, 3), (4, 3), (5, 0)]
print(*point(curve, Fraction(1, 2)))
for part in split(curve, Fraction(1, 2)):
    print([f"{x} {y}" for x, y in part])
print([len(polyline(curve, 10**-k)) for k in range(6)])
```

```text output
5/2 9/4
['0 0', '1/2 3/2', '3/2 9/4', '5/2 9/4']
['5/2 9/4', '7/2 9/4', '9/2 3/2', '5 0']
[3, 9, 33, 65, 257, 1025]
```

### Rules

- A point is a tuple of two numbers. There are 2 to 8 control points.
- `point` and `split` only add, subtract and multiply. So if the coordinates and `t` are `int` or `Fraction`, the results are exact. `control` is not changed.
- The first and the last point of `polyline` are the first and the last control point.
- `polyline` cuts a part in the middle, at $t = \frac12$, as long as one of its control points is farther than `tolerance` from the segment between its two ends. A part without such a point is not cut.
- Points on a straight line from one end to the other need no cut. `tolerance` is larger than 0.

### Hints

<details>
<summary>Hint 1: the triangle of points</summary>

Write down all rounds below each other: four points, three, two, one. Where in this triangle do you find the control points of the left part? And of the right one?

</details>

<details>
<summary>Hint 2: flat enough</summary>

Why is it enough to look at the control points, and never at the curve? The curve does not leave the area that they span. And if a part is not flat enough, `split` gives you two parts, each of which is a curve of the same kind.

</details>

<details>
<summary>Hint 3: distance from a segment</summary>

Go from one end to the foot of the perpendicular. The foot is at the fraction $s = \frac{(P - A)\cdot(B - A)}{(B - A)\cdot(B - A)}$ of the way. If $s$ is below 0 or above 1, the closest point is one of the ends. And the two ends can be the same point.

</details>

## Theory

### What the rounds compute

For three control points,

$$(1-t)\big[(1-t)P_0 + tP_1\big] + t\big[(1-t)P_1 + tP_2\big] = (1-t)^2 P_0 + 2t(1-t) P_1 + t^2 P_2$$

In general the weight of $P_k$ is $\binom nk t^k (1-t)^{n-k}$, because there are $\binom nk$ ways through the triangle that take the "$t$" side exactly $k$ times. These weights are not negative, and their sum is $\big((1-t) + t\big)^n = 1$. So each point of the curve is a weighted mean of the control points. It cannot lie outside of the area that they span.

That is what makes `polyline` safe. All points at most a distance $\varepsilon$ away from a segment form a region without dents. If the control points lie in it, every weighted mean of them does, and so does the whole curve.

### Why the triangle contains both parts

The left part is the curve for the times from 0 to $t$. At a time $ut$ of the whole, the left part is at its own time $u$. The first points of the rounds are $P_0$, then the point at $t$ of the way from $P_0$ to $P_1$, and so on. Each is the curve of the first $k + 1$ control points at the time $t$. If one puts these into the formula with the time $u$, the weights combine to those for $ut$. The right part is the same, seen from the other end.

## Explanation

Paul de Casteljau found the rounds at Citroën in 1959, and Pierre Bézier used the same curves at Renault. Neither was allowed to publish at first. They wanted to describe the shape of a car by a few numbers.

The size of the error falls fast: each cut in the middle makes the distance from the straight line about four times smaller. So a tolerance that is a hundred times smaller needs about ten times as many points, as the example shows. A program that draws letters cuts until the error is less than a fraction of a pixel. A small letter gets few lines and a large one many.

Fonts of the TrueType kind use three control points for each piece, those of the PostScript kind use four. A circle is not among these curves, however many control points one takes. With four of them, a quarter of a circle is right up to 0.03% of the radius.

## Afterwards

<details>
<summary>How do you find a point of a Bézier curve from its control points?</summary>

Go the fraction t of the way between each two neighbors. Repeat this with the new points until one is left.

</details>

<details>
<summary>Why does a Bézier curve stay inside the area of its control points?</summary>

Each of its points is a weighted mean of them, with weights that are not negative and have the sum 1.

</details>

<details>
<summary>What does a program do to draw a curve with straight lines?</summary>

It cuts the curve into halves until each part is so flat that nobody sees the difference.

</details>
