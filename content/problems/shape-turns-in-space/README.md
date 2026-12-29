---
name: shape-turns-in-space
title: Two turns are one turn, but which? (quaternions)
tags: [geometry, rotations, vectors]
difficulty: Intermediate
---

## Statement

Turn a phone by a quarter around its long side, then by a quarter around its short side. The result is a single turn around some slanted axis. Which one, and by how much? Angles do not add up in space, and the order matters. In 1843 William Rowan Hamilton found numbers with four parts whose multiplication gives the answer. Phones, satellites and computer games compute with them today.

A *quaternion* is an array $(w, x, y, z)$, or a number $w$ together with a vector $v = (x, y, z)$. The product of two is

$$(w_1, v_1) \cdot (w_2, v_2) = (w_1 w_2 - v_1 \cdot v_2,\ \ w_1 v_2 + w_2 v_1 + v_1 \times v_2)$$

with the dot product and the cross product of the two vectors.

A turn by the angle $\theta$ around the axis with the unit vector $u$ is the quaternion $q = \left(\cos\frac{\theta}{2},\ \sin\frac{\theta}{2}\, u\right)$. It carries the vector $v$ to the vector part of $q \cdot (0, v) \cdot \bar q$, where $\bar q$ has the opposite vector part. Write four functions.

- `turn(axis, angle)` returns the quaternion for a turn around an axis. The axis can have any length except 0.
- `times(p, q)` returns the product $p \cdot q$.
- `rotate(q, v)` returns the vector to which $q$ carries $v$.
- `axis_angle(q)` returns the axis as a unit vector and the angle between 0 and $\pi$.

### Example

First a quarter around the $x$ axis, then a quarter around the $y$ axis. The turn that comes first stands on the right.

```python
import numpy as np
first, then = turn([1, 0, 0], np.pi / 2), turn([0, 1, 0], np.pi / 2)
axis, angle = axis_angle(times(then, first))
print(axis.round(3), np.degrees(angle).round(6))
axis, angle = axis_angle(times(first, then))
print(axis.round(3), np.degrees(angle).round(6))
print(rotate(times(then, first), [1, 0, 0]).round(6) + 0.0)
```

```text output
[ 0.577  0.577 -0.577] 120.0
[0.577 0.577 0.577] 120.0
[ 0.  0. -1.]
```

### Rules

- Angles are in radians, of any size and sign. Seen from the tip of the axis, a positive angle turns counterclockwise.
- The quaternions for `rotate` and `axis_angle` have the length 1 up to rounding errors.
- `axis_angle` is never called for a turn that changes nothing. For an angle of $\pi$, the axis and its opposite are both right.
- Small angles are exact too: for a turn by $10^{-9}$, the angle has a relative error below $10^{-6}$.
- Vectors come as lists or arrays with three numbers, results are arrays of floats.

### Hints

<details>
<summary>Hint 1: the angle from a quaternion</summary>

The length of the vector part is $\sin\frac{\theta}{2}$, and the first number is $\cos\frac{\theta}{2}$. Use both.

</details>

<details>
<summary>Hint 2: when the angle comes out larger than a half turn</summary>

The quaternions $q$ and $-q$ carry each vector to the same place. For one of them, the first number is not negative.

</details>

## Theory

### Why half the angle

Let $u$ be a unit vector and $q = (c, s\,u)$ with $c^2 + s^2 = 1$.

*Along the axis:* the quaternions $q$ and $(0, u)$ commute, as the cross product $u \times u$ is 0. So $q\,(0, u)\,\bar q = (0, u)\, q \bar q = (0, u)$, and the axis stays where it is.

*Across the axis:* let $v$ be perpendicular to $u$. Then

$$q \cdot (0, v) = (0,\ c\,v + s\,u \times v)$$

and this vector is $v$, turned around $u$ by the angle whose cosine is $c$. For such a $v$ one has $(0, v)\,\bar q = q\,(0, v)$, because moving $v$ past $u$ changes the sign of the cross product. So the multiplication by $\bar q$ from the right turns once more by the same angle. Both sides together turn by twice the angle, and for $\theta$ in the end one has to put in $\frac{\theta}{2}$.

### Two turns make one

First $q$, then $p$: $v$ goes to $p\,(q\,v\,\bar q)\,\bar p = (p q)\, v\, \overline{(p q)}$. So the product $pq$ does both at once. The product of two quaternions of length 1 has the length 1, so it is again of the form $(\cos\frac{\theta}{2}, \sin\frac{\theta}{2} u)$. That is a proof that any two turns in space are together a single turn around some axis.

For the example: $\cos 45° \cdot \cos 45° = \frac{1}{2}$ is the first number of the product, so $\frac{\theta}{2} = 60°$. Two quarter turns make a third of a turn, around a diagonal of the cube.

## Explanation

Nine numbers in a matrix describe a turn as well, but quaternions need four. After many multiplications a matrix is no longer a turn, because of rounding errors, and is hard to repair. A quaternion is divided by its length. And the three angles that pilots use for roll, pitch and yaw fail at some positions, where two of the three axes fall together. Quaternions have no such position.

There is one oddity. $q$ and $-q$ are the same turn. If one turns something slowly by 360 degrees, the quaternion goes from $1$ to $-1$, and only after 720 degrees it is back at 1. One can feel this: hold a plate on your flat hand and turn it once around, always upright. Your arm is twisted. After a second turn in the same direction, it is free again.

Olinde Rodrigues had the rule for two turns three years before Hamilton, in 1840, but without the numbers. The [turns of a cube](group-painted-cube) are the 24 cases with the angles 90, 120 and 180 degrees, and the one that changes nothing.

## Afterwards

<details>
<summary>How does a quaternion describe a turn by the angle θ around the axis u?</summary>

As (cos θ/2, sin θ/2 · u). It carries v to q v q̄.

</details>

<details>
<summary>Which quaternion stands for "first q, then p"?</summary>

The product p · q, with the first turn on the right.

</details>

<details>
<summary>Why do q and −q give the same turn?</summary>

In q v q̄ the sign appears twice and cancels.

</details>
