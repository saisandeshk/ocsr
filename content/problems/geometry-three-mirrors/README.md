---
name: geometry-three-mirrors
title: Every move is at most three mirrors (motions of the plane)
tags: [geometry, transformations, symmetry]
difficulty: Advanced
---

## Statement

Lay a triangle made of paper on the table, push it, turn it, turn it over if you like, and let it lie somewhere else. However you did it, the same can be done with mirrors, and three are always enough. In this way one sees which moves there are at all: there are only five kinds.

A point is a tuple of two whole numbers or `Fraction`s. A mirror is given by two different points `(p, q)` that it exchanges. It is the line of all points that are equally far from both. The image of a point $x$ is

$$x - 2\, \frac{(x - m) \cdot (q - p)}{(q - p) \cdot (q - p)}\, (q - p), \qquad m = \frac{p + q}{2}$$

where $\cdot$ is the dot product $u_1 v_1 + u_2 v_2$. Write three functions. `before` and `after` are lists of the three corners of a triangle, in the same order and with the same side lengths.

- `reflect(x, mirror)` returns the image of the point `x`, exactly.
- `mirrors(before, after)` returns a list of as few mirrors as possible that carry each corner of `before` to the same corner of `after`, one mirror after the other in the order of the list.
- `kind(before, after)` returns what sort of move it is: `"nothing"`, `"mirror"`, `"shift"`, `"turn"` around a point, or `"glide"`, which is a mirror and a shift along it.

### Example

A quarter turn, a shift, and the way in which footprints in the snow follow each other.

```python
foot = [(0, 1), (3, 1), (3, 2)]
moves = {
    "quarter turn": [(-1, 0), (-1, 3), (-2, 3)],
    "shift": [(5, 0), (8, 0), (8, 1)],
    "next step": [(4, -1), (7, -1), (7, -2)],
}
for name, after in moves.items():
    print(f"{name:12} {len(mirrors(foot, after))} mirrors, a {kind(foot, after)}")
print(mirrors(foot, moves["shift"]))
print(reflect((3, 1), ((0, 0), (1, 2))))
```

```text output
quarter turn 2 mirrors, a turn
shift        2 mirrors, a shift
next step    3 mirrors, a glide
[((0, 1), (5, 0)), ((Fraction(29, 13), Fraction(15, 13)), (8, 0))]
(Fraction(2, 1), Fraction(-1, 1))
```

### Rules

- The coordinates of results are exact: whole numbers or `Fraction`s, never floats.
- The three corners do not lie on one line. Both triangles always have the same side lengths, and corner $i$ goes to corner $i$.
- If the triangle has not moved, the list is empty.
- There are several right lists of mirrors, and any one with the smallest number is accepted.

### Hints

<details>
<summary>Hint 1: one corner after the other</summary>

Which mirror carries the first corner to its place? After it, all three corners lie somewhere else than before, but the first one is right.

</details>

<details>
<summary>Hint 2: do not lose what you have</summary>

Now take the mirror that exchanges the second corner, where it is now, with its place. Why does the first corner stay where it is? How far is it from both?

</details>

<details>
<summary>Hint 3: from the number to the kind</summary>

One mirror turns the triangle over, two mirrors turn it back. What do two mirrors do if they are parallel, and what if they cross? For two mirrors you can also look at the sides: in a shift they all keep their direction.

</details>

## Theory

### Why three are enough

Let the corners be $A, B, C$ and their places $A', B', C'$. If $A \ne A'$, the mirror that exchanges the two brings $A$ to its place. Let $B_1$ be where $B$ is now. Mirrors do not change distances, so $|A' B_1| = |A B| = |A' B'|$. The point $A'$ is equally far from $B_1$ and $B'$, so it lies *on* the mirror that exchanges these two, and stays. The same argument works for $C$ with two points that stay. After at most three mirrors, all corners are right.

And with the three corners the whole plane is fixed: a point is determined by its distances from three points that are not on a line.

### Why this gives the smallest number

After an odd number of mirrors the triangle is turned over, and after an even number it is not. So 1 or 3 is decided by the triangle, and so is 0 or 2. The remaining question is whether three were used where one is enough. If a single mirror carries $A$ to $A' \ne A$, it is exactly the one that exchanges them, and then $B$ and $C$ are right as well.

### The five kinds

Two crossing mirrors are a turn around the crossing point, by twice the angle between them. Two parallel ones are a shift, by twice their distance. Three are one mirror or a glide. There is no sixth kind.

## Explanation

The mirror is stored as the pair of points that it exchanges, and not as a line with a slope. Such a line would need a case of its own when it stands upright. All coordinates stay fractions, because a reflection only adds, multiplies and divides, so the comparison with the place where a corner should be is exact.

`kind` decides between a turn and a shift by one side. If the way from $A$ to $B$ is the same as that from $A'$ to $B'$, and the triangle is not turned over, all points have moved by the same amount.

In a kaleidoscope, two mirrors at an angle of 60° show all moves that can be made of them, and there are six. In space, four mirrors are enough, and in $n$ dimensions $n + 1$. This is called the theorem of Cartan and Dieudonné. Numerical programs build a rotation from reflections, because these are cheap and exact in form: this is how [a mirror clears a column](math-householder-reflections) in the QR decomposition.

## Afterwards

<details>
<summary>What do two mirrors do, one after the other?</summary>

If they cross, a turn around the crossing point by twice the angle between them. If they are parallel, a shift by twice their distance.

</details>

<details>
<summary>Which kinds of moves of the plane keep all distances?</summary>

Shifts, turns, mirrors and glides, and the move that changes nothing.

</details>

<details>
<summary>Why does the second mirror not undo the work of the first?</summary>

The first corner is equally far from the present place of the second corner and from its goal. So it lies on the second mirror and does not move.

</details>
