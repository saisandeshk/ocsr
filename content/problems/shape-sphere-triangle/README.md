---
name: shape-sphere-triangle
title: A triangle with three right angles (geometry on a sphere)
tags: [geometry, curvature, vectors]
difficulty: Intermediate
---

## Statement

Walk from the North Pole to the equator, turn left by a right angle, walk a quarter of the way around the Earth, turn left again by a right angle, and walk north. You are back at the pole, and you have walked around a triangle with three right angles. On a sphere the angles of a triangle add up to more than 180 degrees, and the surplus tells how large the triangle is.

The sphere has the radius 1, and its points are unit vectors with three components. The shortest way between two points is an arc of a *great circle*, a circle around the center of the sphere. The sides of a triangle are such arcs. All angles are in radians. Write four functions.

- `place(latitude, longitude)` gets two angles in degrees and returns the point $(\cos\varphi \cos\lambda, \cos\varphi \sin\lambda, \sin\varphi)$ with the latitude $\varphi$ and the longitude $\lambda$.
- `distance(a, b)` returns the length of the shortest way between two points. As the radius is 1, it is the angle between the two vectors.
- `angles(a, b, c)` returns the three angles of the triangle at `a`, `b` and `c`.
- `area(a, b, c)` returns the area of the triangle.

### Example

The walk from the pole. Then a flight from Berlin to Tokyo on a sphere with the radius of the Earth, 6371 km, and the latitude of the point half way.

```python
import numpy as np
pole, here, there = place(90, 0), place(0, 0), place(0, 90)
print(np.degrees(angles(pole, here, there)).round(6))
print(round(area(pole, here, there), 6))
berlin, tokyo = place(52.5, 13.4), place(35.7, 139.7)
print(round(6371 * distance(berlin, tokyo)))
middle = (berlin + tokyo) / np.linalg.norm(berlin + tokyo)
print(np.degrees(np.arcsin(middle[2])).round(1))
```

```text output
[90. 90. 90.]
1.570796
8917
64.2
```

### Rules

- `place` returns an array with three floats, and the points of the other functions are such arrays.
- `distance` is exact to $10^{-12}$ of its value, or to $10^{-15}$ if this is more, for points that are nearly the same and for points that are nearly opposite as well. `np.arccos` alone is not good enough for that.
- The three corners of a triangle do not lie on one great circle, and no two of them are opposite. Each angle is between 0 and $\pi$.
- Angles and areas are exact to $10^{-9}$.

### Hints

<details>
<summary>Hint 1: a small angle</summary>

The cosine of a tiny angle is 1 up to the last digit, so all information is lost. The length of the cross product is the sine of the angle. Use both together, with `np.arctan2`.

</details>

<details>
<summary>Hint 2: the direction of a side</summary>

At the corner $a$, in which direction does one leave for $b$? Take $b$ and remove the part that points in the direction of $a$. The angle at $a$ lies between two such directions.

</details>

<details>
<summary>Hint 3: the area</summary>

Compute the three angles of the example, and compare their sum with 180 degrees. The triangle there is one eighth of the sphere, whose whole area is $4\pi$.

</details>

## Theory

### The surplus is the area

Two great circles through a point $a$ and its opposite $-a$ cut the sphere into four slices. A slice with the angle $\alpha$ is the part $\frac{\alpha}{2\pi}$ of the whole area $4\pi$, so it has the area $2\alpha$.

Now take a triangle with the angles $\alpha, \beta, \gamma$ and the area $A$. At each corner, take the slice that contains the triangle, and the opposite slice. That gives six slices with the total area $2(2\alpha + 2\beta + 2\gamma)$. They cover the whole sphere. The triangle is covered three times, once from each corner, and so is the opposite triangle, which has the same area. Everything else is covered once. So

$$4\alpha + 4\beta + 4\gamma = 4\pi + 2A + 2A$$

and therefore $A = \alpha + \beta + \gamma - \pi$.

### What this says about flat maps

Suppose a map of a country showed all distances correctly. Then straight lines on the map would be shortest ways on the sphere, and all triangles would keep their sides and their angles. But on the paper the sum of the angles is $\pi$, and on the sphere it is more. So there is no such map, not even for a small country.

A small triangle has a small surplus. In a triangle with sides of about 100 km on the Earth it is about $\frac{1}{10{,}000}$ of a radian, and one does not notice that the Earth is round.

## Explanation

The flight from Berlin to Tokyo passes north of 66 degrees, much farther north than both cities. On the usual world map this looks like a detour. The straight line on that map, with the compass always at the same angle, would be 10,154 km long in place of 8917 km.

With `np.arccos` of the dot product, the distance of two points on the Earth that are one meter apart is wrong from the third digit on: the cosine differs from 1 by about $10^{-14}$, and a float near 1 has steps of $10^{-16}$. For a distance of a few centimeters one gets 0.

The formula for the area is named after Albert Girard, who published it in 1629. The other case exists too: on a surface that is bent like a saddle, the sum of the angles is less than $\pi$, and the area is what is missing. In both geometries there are no similar triangles of different size, since the angles determine the area.

## Afterwards

<details>
<summary>What do the angles of a triangle on a sphere of radius 1 add up to?</summary>

To π plus the area of the triangle.

</details>

<details>
<summary>Why can no flat map show all distances of a country correctly?</summary>

It would also keep all angles. But the angles of a triangle add up to π on paper and to more on the sphere.

</details>

<details>
<summary>How do you compute a small angle between two unit vectors without losing digits?</summary>

With arctan2 of the length of the cross product and the dot product. The arccosine is useless near 1.

</details>
