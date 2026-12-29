---
name: geometry-tiles-at-a-corner
title: Which tiles leave no gap around a corner?
tags: [geometry, angles, fractions]
difficulty: Beginner
---

## Statement

Around each corner of a tiled floor, the angles of the tiles add up to a full turn. Four squares do that, and so do six triangles or three hexagons. Three pentagons leave a gap, and four do not fit. You may also mix: two octagons and a square. How many ways are there in all, if every tile is a regular polygon? The answer is a small number, and in one of the ways a tile has 42 corners.

The angles of a polygon with $n$ corners add up to $(n - 2) \cdot 180°$. In a regular one they are all equal, so each is

$$w(n) = 180° - \frac{360°}{n}$$

Write two functions.

- `angle(n)` returns the angle of a regular polygon with $n \ge 3$ corners in degrees, as an exact `Fraction`.
- `corners(degrees)` returns all ways to fill an angle of `degrees` with regular polygons, each touching with one corner. A way is a tuple of the numbers of corners in increasing order, such as `(4, 8, 8)`. The list is sorted.

### Example

All ways around a full turn. Then the ways along a straight edge, such as a wall.

```python
print(angle(5), angle(7))
ways = corners(360)
print(len(ways), max(max(way) for way in ways))
for i in range(0, 17, 5):
    print(*ways[i:i + 5])
print(corners(180))
```

```text output
108 900/7
17 42
(3, 3, 3, 3, 3, 3) (3, 3, 3, 3, 6) (3, 3, 3, 4, 4) (3, 3, 4, 12) (3, 3, 6, 6)
(3, 4, 4, 6) (3, 7, 42) (3, 8, 24) (3, 9, 18) (3, 10, 15)
(3, 12, 12) (4, 4, 4, 4) (4, 5, 20) (4, 6, 12) (4, 8, 8)
(5, 5, 10) (6, 6, 6)
[(3, 3, 3), (3, 6), (4, 4)]
```

### Rules

- The order around the corner does not matter: `(3, 3, 4, 3, 4)` and `(3, 3, 3, 4, 4)` are one way, and it is written `(3, 3, 3, 4, 4)`.
- `degrees` is a whole number from 1 to 360. If there is no way, the list is empty.
- Every way has to be found, however many corners its tiles have. A fixed limit for $n$ is no proof that nothing was missed.
- Use no floats. The angle of a polygon with 7 corners is $128\frac{4}{7}$ degrees, and in floats the sum can miss 360 by a little.

### Hints

<details>
<summary>Hint 1: how many tiles can there be?</summary>

The smallest angle is that of the triangle. How many of these fit into a full turn? And no angle reaches 180°, so how many tiles do you need at least?

</details>

<details>
<summary>Hint 2: one tile after the other</summary>

Choose the tile with the fewest corners first, and fill the angle that is left with tiles that have at least as many. That is the same task with a smaller angle.

</details>

<details>
<summary>Hint 3: when to stop with n</summary>

If $k$ tiles are still to come and the first of them has the smallest angle, then its angle is at most the $k$-th part of what is left. So for a fixed $k$, there is a largest $n$ for the first tile as soon as that part is smaller than 180°. And the last tile has no choice at all.

</details>

## Theory

### From angles to fractions

Divide by 360. Tile $i$ takes the part $\frac12 - \frac{1}{n_i}$ of a full turn. With $k$ tiles around a corner,

$$\frac{1}{n_1} + \frac{1}{n_2} + \dots + \frac{1}{n_k} = \frac{k}{2} - 1$$

Each $n_i$ is at least 3, so the left side is at most $\frac{k}{3}$, and it follows that $k \le 6$. The left side is positive, so $k \ge 3$. For $k = 6$ all tiles are triangles. For $k = 3$ one looks for three fractions $\frac{1}{n}$ with the sum $\frac12$, and that has the most solutions, ten of them.

### Why there is a largest tile

Let $n_1 \le n_2 \le n_3$ with the sum $\frac12$. The first fraction is the largest, so it is at least $\frac16$, and $n_1 \le 6$. For $n_1 = 3$ the others have to give $\frac16$. Then $n_2$ is at most 12, and at least 7, since $\frac16$ alone is already used up at 6. With $n_2 = 7$, the last one is $\frac16 - \frac17 = \frac{1}{42}$. So each choice leaves finitely many for the next one, and the search is complete. That is a proof by cases, done by a program.

## Explanation

The solution asks for each number of tiles separately. Then for each tile there is a largest $n$, because the tile with the fewest corners has at most the average angle. Whoever loops over $n$ up to 50 finds the same list for 360 degrees and has no reason to believe that it is complete.

Filling a corner is necessary for a floor and not enough. `(5, 5, 10)` fits around a point, and still there is no floor in which every corner looks like that: around a pentagon, the pentagons and decagons would have to alternate, and 5 is odd. Of the 17 ways, 10 appear in floors in which all corners look the same. Three of them use a single kind of tile. One of the ten, `(3, 3, 3, 4, 4)`, can be laid in two orders, so there are 11 such floors.

The same search with the condition *smaller* than 360 gives the solids: at the corner of a cube three squares meet, at that of a soccer ball two hexagons and a pentagon, `(5, 6, 6)`. What is missing to the full turn is what bends the surface.

## Afterwards

<details>
<summary>What is the angle of a regular polygon with n corners, and why?</summary>

180° − 360°/n. Whoever walks around it turns by 360° in all, so by 360°/n at each corner, and the inner angle is the rest to 180°.

</details>

<details>
<summary>Which regular polygons tile a floor alone?</summary>

Triangles, squares and hexagons: their angles 60°, 90° and 120° divide 360°.

</details>

<details>
<summary>Why are there only finitely many ways to fill a corner with regular tiles?</summary>

There are 3 to 6 tiles. The one with the fewest corners has at most the average angle, which limits it, and the same holds for the rest.

</details>
