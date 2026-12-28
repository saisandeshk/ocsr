---
name: math-vector-projection
title: How far is the house from the road?
tags: [math, linear-algebra, geometry]
difficulty: Intermediate
---

## Statement

A road runs straight from $a$ to $b$, and a house stands at $p$. Which place on the road is the closest one? A map answers this for every tap on the screen, and a robot does when it asks how far it is from the next wall.

Seen from $a$, the way to the house is $p - a$, and the road runs along $r = b - a$. The part of the first that lies along the second is its *projection*, the shadow that it casts on the road:

$$t = \frac{(p - a) \cdot r}{r \cdot r}, \qquad \text{shadow} = t\, r$$

$t$ says where the shadow ends, as a share of the road: 0 is at $a$, 1 at $b$. A road does not go on forever, so there is one more thing to think of.

Write `nearest_on_segment(p, a, b)`. All three have the shape $(D,)$. Return the point between $a$ and $b$, ends included, that is closest to $p$, as an array $(D,)$.

### Example

The road goes from $(0, 0)$ to $(10, 0)$. The first house stands beside it, the second one behind its end.

```python
a, b = np.array([0.0, 0.0]), np.array([10.0, 0.0])
for p in (np.array([3.0, 4.0]), np.array([13.0, 4.0])):
    q = nearest_on_segment(p, a, b)
    print(q, np.linalg.norm(p - q))
```

```text output
[3. 0.] 4.0
[10.  0.] 5.0
```

### Rules

- If $a$ and $b$ are the same point, the road is that point, and it is the answer.
- It works in any number of dimensions from 1 on, and also for whole numbers.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: first a road without ends</summary>

On the endless line, the closest point is the end of the shadow, $a + t\, r$. Where is it for a house behind $b$, and what is $t$ there?

</details>

<details>
<summary>Hint 2: then the ends</summary>

For which $t$ does the point lie on the road? What is the closest place if $t$ is 1.3, or $-0.2$?

</details>

## Theory

### Why the shadow ends at the closest point

Look for the $t$ that makes the distance from $p$ to $a + t r$ smallest. With $w = p - a$, its square is

$$\lVert w - t r \rVert^2 = w \cdot w - 2t\, w \cdot r + t^2\, r \cdot r$$

This is a parabola in $t$. Its derivative, $-2\, w \cdot r + 2t\, r \cdot r$, is 0 at $t = \frac{w \cdot r}{r \cdot r}$.

At that place, what is left over stands at a right angle to the road: $(w - t r) \cdot r = 0$. The two say the same. As long as the rest still leans to one side, one could walk a little farther along the road and come closer.

### Why cutting off is enough

The parabola falls until its lowest point and rises after it. If that point lies beyond the end of the road, the distance falls along the whole road, so the end is the best place on it.

## Explanation

The one line that matters is the clip of $t$ to the range from 0 to 1. Clipping the coordinates of the point in place of $t$ gives the same for a road along an axis and a wrong place for a slanted one.

A frequent slip is to divide by $\lVert r \rVert$ in place of $r \cdot r = \lVert r \rVert^2$. It does not show if $r$ has length 1. The formula needs the division twice: once because the dot product grows with the length of $r$, and once because $t$ counts in units of $r$.

Projections are at work wherever something is to be split into a part that a model can explain and a rest. [Least squares](problem-46-linear-regression-normal-equation) projects the data on what the columns can reach, and [Gram-Schmidt](math-gram-schmidt) subtracts one shadow after the other.

## Afterwards

<details>
<summary>What is the projection of $w$ on $r$?</summary>

$\frac{w \cdot r}{r \cdot r}\, r$, the part of $w$ that lies along $r$.

</details>

<details>
<summary>How do you recognize the closest point on a line?</summary>

The way from it to the point outside stands at a right angle to the line.

</details>

<details>
<summary>On a segment from $a$ to $b$, what changes?</summary>

The position $t$ is cut off at 0 and 1. If the shadow ends beyond the road, the nearer end is the closest point.

</details>
