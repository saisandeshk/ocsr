---
name: geometry-area-by-counting
title: The area of a field from its corners, and how many trees fit in (shoelace and Pick)
tags: [geometry, area, number theory]
difficulty: Intermediate
---

## Statement

A surveyor walks around a field and writes down the coordinates of its corners. From this list alone one gets the area, whatever the shape is. And if a tree stands on every point with whole coordinates, one also gets the number of trees, without looking at a single one of them.

A field is a list of corners, tuples of two whole numbers, in the order in which one walks around it, in either direction. The last corner is joined to the first one, and the edge does not cross itself. Write three functions.

- `area(corners)` returns the area as an exact `Fraction`:

$$A = \frac12 \left| \sum_i \left( x_i\, y_{i+1} - x_{i+1}\, y_i \right) \right|$$

- `on_edge(corners)` returns how many points with whole coordinates lie on the edge, the corners included.
- `inside(corners)` returns how many points with whole coordinates lie inside, without those on the edge. Georg Pick found in 1899 that this follows from the other two. If $i$ points lie inside and $b$ on the edge, then

$$A = i + \frac{b}{2} - 1$$

### Example

A triangle, a field with a dent, and a triangle with a side of a million, which holds more trees than anyone could count.

```python
print(area([(0, 0), (4, 0), (0, 3)]), on_edge([(0, 0), (4, 0), (0, 3)]))
dented = [(0, 0), (6, 0), (6, 5), (3, 2), (0, 5)]
print(area(dented), on_edge(dented), inside(dented))
print(inside([(0, 0), (1_000_000, 1), (1, 1_000_000)]))
```

```text output
6 8
21 22 11
499999500000
```

### Rules

- There are at least three corners, and none stands twice in the list. The area is larger than 0.
- A corner may lie on a straight edge, between its two neighbors.
- Coordinates may be negative, and as large as $10^{12}$. So no loop may run over the points.
- `on_edge` and `inside` return an `int`. No floats.

### Hints

<details>
<summary>Hint 1: points on one side</summary>

From (0, 0) to (6, 4): which points with whole coordinates lie on the way? How large is the smallest step that leads from one to the next, and how many of these steps are there?

</details>

<details>
<summary>Hint 2: each corner once</summary>

If you count for each side its first corner and the points between, but not its last corner, what is the sum over all sides?

</details>

## Theory

### Why the sum is the area

Take one side, from $(x_1, y_1)$ to $(x_2, y_2)$. The triangle between it and the origin has the area $\frac12 (x_1 y_2 - x_2 y_1)$, positive if one passes the origin counterclockwise and negative otherwise. If you walk once around the field, the ray from the origin to you sweeps over the plane. What lies in the field is swept once more in one direction than in the other. What lies outside is swept equally often in both, and cancels.

### Points on a side

The way from $(x_1, y_1)$ to $(x_2, y_2)$ is $(d_x, d_y)$. A point on it with whole coordinates is reached by a step $t \cdot (d_x, d_y)$ for which both parts are whole. If $g$ is the greatest common divisor of $d_x$ and $d_y$, these are the $t = \frac{1}{g}, \frac{2}{g}, \dots, 1$. So each side has $g$ points, if one leaves out its beginning.

### Why Pick's formula is true

Give each field the number $W = i + \frac{b}{2} - 1$. If two fields are joined along a common edge with $k$ points, then $k - 2$ of these are now inside, and the two ends stay on the edge. Count both sides, and you see that $W$ of the whole is the sum of the two. The area adds up in the same way. For a rectangle with sides $m$ and $n$,

$$(m-1)(n-1) + \frac{2(m + n)}{2} - 1 = mn$$

which is the area. A right triangle is half a rectangle, any triangle is a rectangle with some right triangles taken away, and every field can be cut into triangles.

## Explanation

The sum is often called the *shoelace formula*, because of the way in which the products cross if one writes the corners below each other. It needs no angles and no lengths, and for whole coordinates it is exact. It takes the numbers in any order in which one walks around: the absolute value takes care of the direction.

`math.gcd` accepts negative numbers and gives $\gcd(0, 5) = 5$, so sides that are level or go up need no case of their own.

$b$ and twice the area are whole numbers, and $2A - b + 2$ is always even. If your program ever gives half a tree, the edge crosses itself.

In three dimensions there is no such formula. The tetrahedra with the corners $(0,0,0)$, $(1,0,0)$, $(0,1,0)$ and $(1, 1, r)$ contain no other point with whole coordinates for any $r$, and their volume $\frac{r}{6}$ can be as large as you like. John Reeve found that in 1957.

## Afterwards

<details>
<summary>How do you compute the area of a polygon from its corners?</summary>

Add up x₁y₂ − x₂y₁ over all sides, take half, and drop the sign. The sign says in which direction the corners are listed.

</details>

<details>
<summary>How many points with whole coordinates lie on the way from (0, 0) to (12, 18)?</summary>

The greatest common divisor is 6, so there are 6 of them, and the starting point in addition.

</details>

<details>
<summary>What does Pick's formula say?</summary>

The area of a polygon with whole coordinates is the number of points inside, plus half the number on the edge, minus 1.

</details>
