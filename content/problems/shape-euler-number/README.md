---
name: shape-euler-number
title: Ball or doughnut? Counting decides (the Euler number)
tags: [topology, geometry, graphs]
difficulty: Intermediate
---

## Statement

A program for 3D printing gets a surface as a long list of triangles. Is it closed? Is it a ball, or does it have a hole like a doughnut? Nobody looks at a picture for that. One counts corners, edges and triangles, and the number $V - E + F$ gives the answer, however the surface is bent and however fine the triangles are.

A surface is a list of triangles, and each triangle is a tuple of three corners. The corners have numbers as names. Two corners of a triangle form an edge. Write three functions.

- `euler(triangles)` returns $V - E + F$: the number of different corners, minus that of the different edges, plus that of the triangles.
- `is_closed(triangles)` returns `True` if the triangles form a surface without a border: each edge belongs to exactly two triangles, and the triangles at each corner form a single ring, in which each one shares an edge with the next.
- `kind(triangles)` gets a closed surface in one piece. It returns `("handles", g)` if the surface has two sides, with $V - E + F = 2 - 2g$, and `("crosscaps", c)` if it has only one, with $V - E + F = 2 - c$.

A surface has *two sides* if one can give each triangle a direction around it, so that the two triangles at each edge run through this edge in opposite directions.

### Example

A tetrahedron, a doughnut with only seven corners, and a surface with one side.

```python
ball = [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]
ring = [(i, (i + 1) % 7, (i + 3) % 7) for i in range(7)]
ring += [(i, (i + 2) % 7, (i + 3) % 7) for i in range(7)]
plane = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1),
         (1, 2, 4), (2, 3, 5), (3, 4, 1), (4, 5, 2), (5, 1, 3)]
for surface in (ball, ring, plane):
    print(euler(surface), is_closed(surface), kind(surface))
print(euler(ball[:3]), is_closed(ball[:3]))
```

```text output
2 True ('handles', 0)
0 True ('handles', 1)
1 True ('crosscaps', 1)
1 False
```

### Rules

- Each triangle has three different corners and appears once in the list. The order of its corners has no meaning, and the list is not empty.
- `euler` and `is_closed` work for every list of triangles. `kind` is only called for closed surfaces in one piece.
- Up to 20,000 triangles take less than two seconds.

### Hints

<details>
<summary>Hint 1: edges without a direction</summary>

The edge from 3 to 5 is the edge from 5 to 3. A `frozenset`, or the sorted pair, is the same for both.

</details>

<details>
<summary>Hint 2: the ring at a corner</summary>

Take the triangles at a corner, and for each of them the edge opposite to the corner. When do these edges form a single closed circle? Two tetrahedra that touch in one corner are the case that has to be refused.

</details>

<details>
<summary>Hint 3: two sides or one</summary>

Give the first triangle a direction. Then the directions of its neighbors are forced, and those of their neighbors, and so on. Either this ends well, or two demands contradict each other.

</details>

## Theory

### Finer triangles change nothing

Put a new corner into the middle of a triangle and connect it with the three others. That makes one more corner, three more edges, and three triangles in place of one: $1 - 3 + 2 = 0$. Put a new corner on an edge and connect it with the opposite corner on both sides: one more corner, three more edges, two more triangles. Again 0. One can show that any two ways to cut the same surface into triangles are connected by such steps and their opposites. So $\chi = V - E + F$ belongs to the surface and not to the triangles.

### Why the ball has 2

Choose edges that connect all corners without a closed path, a *spanning tree*. It has $V - 1$ edges. Now look at the edges that are left, and step from triangle to triangle only across these.

- One can reach every triangle. The tree could only stop you if it cut the surface into two parts, and on a ball only a closed path does this.
- There is no way around in a circle. Such a circle would cut the ball into two parts with corners on both sides, and the tree would have to cross it.

So the edges that are left form a spanning tree of the triangles, with $F - 1$ edges. Together $E = (V - 1) + (F - 1)$, and $V - E + F = 2$.

On a doughnut there are closed paths that cut nothing apart. Two edges are left over, and the number is 0. Each further handle costs two more. A theorem, complete since the 1920s, says that this is all: a closed surface in one piece is a ball with $g$ handles, or a ball with $c \ge 1$ holes that are closed by Möbius strips, the *crosscaps*. With the number $\chi$ and the question of the two sides, the kind is known.

## Explanation

The doughnut with seven corners is remarkable: each corner is connected with every other one. No doughnut can be made with fewer corners. From $V - E + F = 0$ and $3F = 2E$ follows $E = 3V$, but there are at most $\frac{V(V-1)}{2}$ edges, so $V \ge 7$.

The third surface is the projective plane. It cannot be built in our space without crossing itself, but the program does not mind.

The count was found by Leonhard Euler around 1750 for solids with flat faces: a cube has $8 - 12 + 6 = 2$, and a soccer ball $60 - 90 + 32 = 2$. It is the reason that a ball cannot be covered with hexagons alone, three at each corner. If one mixes in pentagons, it takes exactly twelve, for soccer balls and for the shells of many viruses.

## Afterwards

<details>
<summary>What is the Euler number of a ball, and what of a doughnut?</summary>

2 and 0. Each handle takes away 2.

</details>

<details>
<summary>Why does the Euler number not depend on how fine the triangles are?</summary>

Cutting a triangle into three adds one corner, three edges and two triangles, and 1 − 3 + 2 = 0. The other steps of refinement give 0 too.

</details>

<details>
<summary>Is the Euler number enough to know a closed surface?</summary>

Not alone. The doughnut and Klein's bottle both have 0. One also has to know whether the surface has two sides.

</details>
