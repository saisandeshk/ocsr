---
name: geometry-ruler-and-compass
title: A regular pentagon with ruler and compass (Euclid's constructions)
tags: [geometry, constructions]
difficulty: Advanced
---

## Statement

Euclid allows two tools. With the ruler you draw a line through two points. With the compass you draw a circle around one point through another one. New points come from nowhere but the places where lines and circles meet. There are no angles in degrees and no lengths in numbers. All the same, a regular pentagon can be made in this way.

A point is a tuple of two floats. A line is given by two points on it, a circle by its center and a point on it. First write the three ways to get new points:

- `line_line(a, b, c, d)` returns the point in which the line through `a` and `b` meets the line through `c` and `d`, or `None` if they are parallel.
- `line_circle(a, b, center, through)` returns a list of the points in which the line meets the circle, in the direction from `a` to `b`.
- `circle_circle(center1, through1, center2, through2)` returns a list of the points in which two circles meet. The first one lies to the left of whoever goes from `center1` to `center2`.

Then use nothing but these three functions for two constructions:

- `midpoint(a, b)` returns the middle between two points.
- `pentagon(center, corner)` returns the five corners of the regular pentagon in the circle around `center` through `corner`, as a list. The first is `corner`, and the others follow counterclockwise.

For the pentagon, let $O$ be the center and $A$ the corner. Draw the line through $O$ at a right angle to $OA$, and let $U$ and $V$ be its points on the circle. Let $M$ be the middle of $O$ and $U$. The circle around $M$ through $A$ meets the segment from $O$ to $V$ in a point $E$. Then the distance from $A$ to $E$ is the side of the pentagon.

### Example

The circles around two points, each through the other one, are Euclid's first construction. Then a pentagon.

```python
a, b = (0, 0), (1, 0)
print([(round(x, 3), round(y, 3)) for x, y in circle_circle(a, b, b, a)])
print(midpoint((1, 1), (4, 3)))
for x, y in pentagon((0, 0), (1, 0)):
    print(f"{x:6.3f} {y:6.3f}")
```

```text output
[(0.5, 0.866), (0.5, -0.866)]
(2.5000000000000004, 2.0)
 1.000  0.000
 0.309  0.951
-0.809  0.588
-0.809 -0.588
 0.309 -0.951
```

### Rules

- `midpoint` and `pentagon` get every new point from the three functions. They use no coordinates, no roots and no angles. A test counts the circles and lines that you draw with them.
- Where nothing meets, the list is empty. In the tests, a line or circle either misses a circle clearly or meets it in two points.
- The two points of a line are different, and so are the center of a circle and the point on it. The two circles of `circle_circle` have different centers.
- Results are compared up to rounding, with a relative error of $10^{-9}$.

### Hints

<details>
<summary>Hint 1: two circles, or a line and a circle?</summary>

Both circles are $|P - C|^2 = r^2$. If you subtract one equation from the other, the squares cancel, and a line is left. How far is this line from the first center? The rest is Pythagoras.

</details>

<details>
<summary>Hint 2: a right angle from two circles</summary>

Take two points and draw around each the circle through the other. The two points in which the circles meet are equally far from both. What kind of line do they lie on? This gives you the midpoint, and also the line through $O$ at a right angle to $OA$, once you have the point opposite to $A$.

</details>

<details>
<summary>Hint 3: around the circle</summary>

The circle around $A$ through $E$ meets the big circle in both neighbors of $A$. From one of these, the circle through $A$ meets the big circle in $A$ and in the next corner. Think about which of the two points comes first in the list.

</details>

## Theory

### Why this is the pentagon

Let the radius be 1. Then $|OM| = \frac12$, and by Pythagoras $|MA| = \sqrt{1 + \frac14} = \frac{\sqrt5}{2}$. So $|OE| = \frac{\sqrt5 - 1}{2}$, and

$$|AE|^2 = 1 + \left( \frac{\sqrt5 - 1}{2} \right)^2 = \frac{5 - \sqrt5}{2}$$

The side of the regular pentagon is $2 \sin 36°$, and its square is $4 \sin^2 36° = 2 - 2\cos 72°$. With $\cos 72° = \frac{\sqrt5 - 1}{4}$ this is $\frac{5 - \sqrt5}{2}$, the same number.

### What can be constructed, and what cannot

Two lines meet where a linear equation says so. With a circle it is a quadratic one. So each step needs $+$, $-$, $\cdot$, $/$ and at most a square root. Every length that can be constructed from 1 is written with these five, one inside the other. The other way around, each of these five can be constructed.

A cube root is not among them. That is why nobody can double a cube with ruler and compass, and why nobody can cut every angle into three equal parts. It was asked for two thousand years, and Pierre Wantzel proved it in 1837. The regular polygon with 7 corners is impossible as well. The one with 17 is possible: Gauss found that in 1796, when he was 18.

## Explanation

The solution treats two circles as a line and a circle: the line through their common points is known from a subtraction. So all roots are taken in one place.

The order of the points is part of the function. Whoever draws by hand sees which of two points is meant. A program needs a rule, such as "left of the way from the first center to the second". Here one can choose the arguments in such an order that the right point is always at the same place in the list.

Programs that design machines work in this way: a part is a list of constructions, and if a measure is changed, everything is constructed anew. With floats, errors of about $10^{-16}$ come in at each step, and where a circle barely touches a line, a tiny error decides between two points and none. Libraries for geometry compute such decisions exactly.

## Afterwards

<details>
<summary>How do you find the middle between two points with ruler and compass?</summary>

Draw around each the circle through the other. The line through the two common points meets the segment in its middle, at a right angle.

</details>

<details>
<summary>Which numbers can be constructed with ruler and compass?</summary>

Those that are made from whole numbers with the four operations and square roots, also nested ones. Cube roots are out of reach.

</details>

<details>
<summary>Why can two circles meet in two points at most?</summary>

If one subtracts their equations, a line is left on which all common points lie. A line meets a circle at most twice.

</details>
