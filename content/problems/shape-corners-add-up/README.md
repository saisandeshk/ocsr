---
name: shape-corners-add-up
title: All corners together make 720 degrees (curvature)
tags: [curvature, geometry, topology]
difficulty: Intermediate
---

## Statement

Cut open a cube of paper at one corner and press it flat: three squares take 270 degrees, and 90 degrees are missing for a full turn. A cube has eight corners, and together 720 degrees are missing. For a tetrahedron it is 720 as well, and for every other solid without holes. What is missing at a corner is the *curvature* that sits there.

A surface is given by its corners, an array of shape $(V, 3)$, and by its triangles, a list of triples of row numbers. Write three functions. All angles are in radians.

- `defects(points, triangles)` returns for each corner $2\pi$ minus the sum of the angles of all triangles at this corner, as an array of shape $(V,)$.
- `density(points, triangles)` returns for each corner its defect divided by the area that belongs to it, one third of the total area of its triangles.
- `total(points, triangles)` returns the sum of all defects divided by $2\pi$, as a whole number.

### Example

A cube with the sides cut into triangles, and then a doughnut of 1152 triangles, 2 in the large radius and 1 in the small one. Its density goes from the inner to the outer equator.

```python
import numpy as np
cube = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)])
sides = [(0, 1, 3), (0, 3, 2), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4),
         (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 3, 7), (1, 7, 5)]
print(np.degrees(defects(cube, sides)).round(6), total(cube, sides))
i, j = np.indices((48, 12))
u, v = i * np.pi / 24, j * np.pi / 6
reach = 2 + np.cos(v)
ring = np.stack([reach * np.cos(u), reach * np.sin(u), np.sin(v)], -1)
at = np.arange(576).reshape(48, 12)
right, up = np.roll(at, -1, 0), np.roll(at, -1, 1)
both = np.roll(right, -1, 1)
faces = np.stack([at, right, both, at, both, up], -1).reshape(-1, 3)
points = ring.reshape(-1, 3)
print(total(points, faces), density(points, faces)[[6, 4, 2, 0]].round(2))
```

```text output
[90. 90. 90. 90. 90. 90. 90. 90.] 2
0 [-0.96 -0.33  0.2   0.34]
```

### Rules

- The surface is closed, each corner belongs to at least three triangles, and no triangle has the area 0.
- `triangles` is a list of tuples or an integer array of shape $(F, 3)$. The order of the corners in a triangle does not matter.
- `defects` and `density` are exact to $10^{-9}$. `total` returns an `int`.
- 20,000 triangles take less than two seconds.

### Hints

<details>
<summary>Hint 1: the angle at a corner</summary>

Take the two sides that start at the corner, as vectors. The length of their cross product and their dot product give the angle through `np.arctan2`. The length of the cross product is also twice the area.

</details>

<details>
<summary>Hint 2: add to the right rows</summary>

`np.add.at(sums, rows, values)` adds each value to its row, also if a row is named several times.

</details>

## Theory

### Why the total is a whole number

The three angles of a flat triangle add up to $\pi$. So all angles of all $F$ triangles together are $\pi F$. With $V$ corners,

$$\sum \text{defects} = 2\pi V - \pi F$$

At each edge two triangles meet, and each triangle has three edges, so $3F = 2E$ and $F = 2E - 2F$. Put this in:

$$\sum \text{defects} = 2\pi V - \pi (2E - 2F) = 2\pi (V - E + F)$$

The right side is $2\pi$ times [the Euler number](shape-euler-number). For everything that can be bent into a ball it is $4\pi$, or 720 degrees. For a doughnut it is 0. One can dent the surface as one likes: what is added at one corner is taken away at another.

### From corners to smooth surfaces

Make the triangles smaller and smaller. The defect at each corner goes to 0, and so does the area around it. The quotient is the curvature per area. On a sphere of radius $r$, the total is $4\pi$ and the area $4\pi r^2$, so on average the density is $\frac{1}{r^2}$. Where the surface is a saddle, the angles around a corner are more than a full turn, and the density is negative.

For the doughnut with the radii $R$ and $r$, the exact value at the angle $v$ is $\frac{\cos v}{r (R + r \cos v)}$: here $\frac{1}{3}$ outside, 0 on top and $-1$ inside. The triangles of the example come within a few hundredths of it.

## Explanation

A sheet of paper has the density 0, and it keeps it when it is rolled to a tube or a cone, since the distances on the paper do not change. This is a theorem of Gauss from 1827: the curvature can be measured from inside the surface, without looking at it from outside. Therefore a slice of pizza that is bent across does not hang down in the other direction. And an orange peel cannot be pressed flat without tearing.

The rule for solids is older. Descartes wrote it down around 1630, more than a hundred years before Euler counted corners and edges. The version for smooth surfaces is the theorem of Gauss and Bonnet.

One warning: on a grid as regular as this one, the density at each corner gets better as the triangles get smaller. On irregular triangles that is not guaranteed. Cut the triangles of an octahedron into smaller and smaller ones and move all corners to a sphere: at the six old corners the density stays 1.5 times too large, however fine the triangles are. Only averages over many corners can be trusted.

## Afterwards

<details>
<summary>What is the curvature at a corner of a solid?</summary>

The angle that is missing for a full turn: 2π minus the sum of the angles that meet there.

</details>

<details>
<summary>Why is the sum of all defects of a solid without holes 720 degrees?</summary>

The angles of all triangles add up to πF. With 3F = 2E the sum of the defects becomes 2π(V − E + F), and the Euler number of a ball is 2.

</details>

<details>
<summary>A sheet of paper is rolled into a tube. What happens to its curvature in the sense of Gauss?</summary>

Nothing, it stays 0. Distances on the sheet do not change, and the curvature depends only on these.

</details>
