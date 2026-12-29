---
name: trig-solve-a-triangle
title: Distances on a map from angles, and the case with two answers (law of cosines)
tags: [trigonometry, geometry]
difficulty: Intermediate
---

## Statement

A triangle has three sides and three angles. If you know three of these, you mostly know the rest, and for centuries this is how maps were made: one side was measured with a chain, and everything else with angles. But in one case the three numbers fit two different triangles, and a program that returns only one of them sends the ship onto the rocks.

The sides are $a, b, c$, and the angles opposite to them are $\alpha, \beta, \gamma$, in degrees. The law of cosines holds for every side:

$$c^2 = a^2 + b^2 - 2ab \cos\gamma$$

Write three functions.

- `third_side(a, b, gamma)` returns the side $c$, from two sides and the angle between them.
- `angles(a, b, c)` returns `(alpha, beta, gamma)`.
- `third_sides(a, b, alpha)` returns a sorted list of all lengths that the side $c$ can have, if two sides and the angle opposite to $a$ are known. It has zero, one or two entries.

### Example

A ship sees two lighthouses, 4 and 7 miles away, 60° apart. Then the ship knows that it is 7 miles from the first lighthouse and sees the second one 30° to the right of it. The chart says that the two are 4 miles apart. How far is the second one?

```python
print(round(third_side(4, 7, 60), 6))
print([round(x, 6) for x in angles(3, 4, 5)])
print([round(c, 6) for c in third_sides(4, 7, 30)])
print([round(c, 6) for c in third_sides(8, 7, 30)], third_sides(3, 7, 30))
```

```text output
6.082763
[36.869898, 53.130102, 90.0]
[4.125686, 7.998669]
[13.255925] []
```

### Rules

- All sides are larger than 0, and all angles lie between 0° and 180°, without the ends.
- `angles` gets only sides that form a triangle, never a flat one.
- In the tests of `third_sides`, $a \ne b$, and $a$ is never exactly as long as the shortest way to the third side. So there is no case between one answer and two.
- Results are compared with a relative error of $10^{-9}$.

### Hints

<details>
<summary>Hint 1: which law for which side?</summary>

In `third_sides` you know $\alpha$. So write the law of cosines for the side $a$. In it, $c$ is the only unknown. What kind of equation is it?

</details>

<details>
<summary>Hint 2: not every solution is a triangle</summary>

The equation can have two solutions, or none. Which of its solutions cannot be the length of a side?

</details>

## Theory

### Why the law holds

Put the corner with the angle $\gamma$ at the origin and one side along the axis. The other two corners are $(a, 0)$ and $(b\cos\gamma, b\sin\gamma)$. By Pythagoras, the square of their distance is

$$(a - b\cos\gamma)^2 + (b \sin\gamma)^2 = a^2 - 2ab\cos\gamma + b^2$$

because $\cos^2\gamma + \sin^2\gamma = 1$. For a right angle the middle term vanishes, and Pythagoras' theorem is left.

### One, two or no triangles

For the side $a$, the law is a quadratic equation for $c$:

$$c^2 - 2b\cos\alpha \cdot c + (b^2 - a^2) = 0, \qquad c = b \cos\alpha \pm \sqrt{a^2 - b^2 \sin^2\alpha}$$

Picture it: from the corner with the angle $\alpha$ go the distance $b$ along one leg. Then swing the side $a$ around the point that you have reached. The third corner is where this circle meets the other leg. The leg has the distance $b \sin\alpha$ from the point.

- If $a < b\sin\alpha$, the circle does not reach the leg.
- If $b \sin\alpha < a < b$ and $\alpha < 90°$, it meets it twice.
- If $a > b$, the product of the two solutions, $b^2 - a^2$, is negative. So exactly one of them is positive.

## Explanation

`angles` uses the law for each of the three sides, solved for the cosine. One could compute only two and take the rest to 180°. All three from the same formula give a check for free: their sum has to be 180°.

The law of sines, $\frac{a}{\sin\alpha} = \frac{b}{\sin\beta}$, looks shorter for `third_sides`. It gives $\sin\beta$, and there are two angles with this sine, $\beta$ and $180° - \beta$. `math.asin` returns only the first. This is how the second answer gets lost. In the quadratic equation both are plain to see.

For a triangle as thin as a needle, the cosine is close to 1, and the arccosine loses half of the digits. Then one needs [another formula](float-lost-digits).

A GPS receiver knows only distances, and finds its place from them. Maps are made this way today, with satellites as lighthouses.

## Afterwards

<details>
<summary>What does the law of cosines say?</summary>

c² = a² + b² − 2ab cos γ, where γ is the angle between a and b.

</details>

<details>
<summary>Which three known parts of a triangle can fit two different triangles?</summary>

Two sides and an angle that is not between them, if the side opposite to the angle is the shorter one.

</details>

<details>
<summary>What do three angles say about a triangle?</summary>

Its shape, but not its size. At least one side has to be known.

</details>
