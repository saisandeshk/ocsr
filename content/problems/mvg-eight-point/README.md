---
name: mvg-eight-point
title: Two photos, and nobody knows where the cameras were (eight-point algorithm)
tags: [computer vision, geometry, svd]
difficulty: Mastery
---

## Statement

Two photos of the same church, found on the internet. A program has marked a hundred places that look alike in both. Nobody knows where the cameras stood. Still, the pairs are not free: a point of the first photo lies on a ray in the world, and the second camera sees this ray as a line. The partner has to lie on this line.

The *fundamental matrix* $F$, with $3 \times 3$ numbers, holds all of these lines. With $\tilde x = (u, v, 1)$, every correct pair has

$$\tilde x_2^\top F\, \tilde x_1 = 0$$

and $(a, b, c)^\top = F \tilde x_1$ is the line $a u + b v + c = 0$ in the second photo.

Write two functions.

- `fundamental(x1, x2)` finds $F$, `(3, 3)`, from $N \ge 8$ pairs, both `(N, 2)`, where `x1[i]` belongs to `x2[i]`:
  1. Move and scale the points of each photo so that their mean is 0 and their mean distance from it is $\sqrt 2$. Call the two matrices that do this $A$ and $B$.
  2. Each pair of moved points gives one equation, linear in the nine numbers of $F$. Take the solution of length 1 with the smallest sum of squares, as for [the homography](mvg-homography).
  3. Set the smallest singular value of this $\hat F$ to 0.
  4. Return $B^\top \hat F A$, divided by the root of the sum of the squares of its nine numbers.
- `line_distance(F, x1, x2)` returns how many pixels each `x2[i]` lies away from the line of `x1[i]`, as `(N,)`:

$$\frac{\lvert a u_2 + b v_2 + c \rvert}{\sqrt{a^2 + b^2}}$$

### Example

Forty points, seen by two cameras, with half a pixel of noise. The matrix comes from the first 36. Of the other four, two are made wrong: one is moved down by 30 pixels, and one to the right.

```python
rng = np.random.default_rng(0)
K = np.array([[800.0, 0, 640], [0, 800, 360], [0, 0, 1]])
X = rng.uniform([-3, -2, 5], [3, 2, 12], size=(40, 3))
seen = []
for place in ([0, 0, 0], [1, 0, 0]):
    x = (X - place) @ K.T
    seen.append(x[:, :2] / x[:, 2:] + rng.normal(size=(40, 2)) * 0.5)
x1, x2 = seen
F = fundamental(x1[:36], x2[:36])
x2[38] += [0, 30]
x2[39] += [30, 0]
print(line_distance(F, x1[36:], x2[36:]).round(1))
print(np.linalg.svd(F)[1].round(4))
```

```text output
[ 0.6  2.7 29.5  1.6]
[0.9712 0.2382 0.    ]
```

The third pair is caught. The fourth is as wrong, and looks better than the second one, which is right: the second camera stood to the right of the first one, so the lines go from left to right, and the mistake lies along its line.

### Rules

- $F$ and $-F$ say the same. Either is right.
- The result has rank 2: its smallest singular value is 0, up to rounding.
- Fewer than eight pairs raise a `ValueError`.
- All pairs count alike. Nobody looks for wrong ones.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one row of the system</summary>

Write out $\tilde x_2^\top F \tilde x_1$ as a double sum. The number $F_{ij}$ is multiplied by the $i$-th number of $\tilde x_2$ and the $j$-th number of $\tilde x_1$. So the nine factors are an outer product. Which of the two is the row, so that `reshape(3, 3)` gives $F$ and not its transpose?

</details>

<details>
<summary>Hint 2: the matrix that moves the points</summary>

With the mean $(m_x, m_y)$ and the scale $s$, it is $\begin{pmatrix} s & 0 & -s m_x \\ 0 & s & -s m_y \\ 0 & 0 & 1 \end{pmatrix}$.

</details>

<details>
<summary>Hint 3: a rank that is one lower</summary>

`U, S, Vt = np.linalg.svd(F)` takes it apart. Set `S[2]` to 0 and multiply the three together again. Do it before the scales are undone.

</details>

## Theory

### Where the equation comes from

Let the first camera stand at 0, and let a point have the place $X$ there and $X' = RX + t$ in the second one. The three arrows $X'$, $t$ and $RX$ lie in one plane, because the first is the sum of the other two. The cross product $t \times RX$ stands at right angles to this plane, so

$$X' \cdot (t \times R X) = 0$$

A cross product with $t$ is a multiplication by a matrix $[t]_\times$. And $X$ is, up to its length, $K^{-1}\tilde x_1$, and $X'$ is $K^{-1}\tilde x_2$. Lengths do not matter where the result is 0. So

$$\tilde x_2^\top \underbrace{K^{-\top} [t]_\times R\, K^{-1}}_{F}\, \tilde x_1 = 0$$

### Why the rank is 2

$[t]_\times$ takes $t$ itself to 0, so it has no inverse, and neither has $F$. What does that mean in the picture? All lines in the second photo go through one point: the place where the first camera would be seen. If $F$ had rank 3, there would be no such point, and the lines would miss each other.

With noise, the smallest sum of squares gives a matrix of rank 3. The nearest one of rank 2 is the one with the smallest singular value set to 0.

### Why the points are moved first

In pixels, the nine columns of the system reach from 1 to about a million, and the noise in the large ones drowns the small ones. Here is the mean distance of 50 *other*, exact points from their lines, in pixels, with half a pixel of noise in the points that made $F$. Each number is the median of 300 trials.

| pairs | points moved and scaled | points as they are |
| --- | --- | --- |
| 8 | 3.2 | 13.0 |
| 20 | 0.5 | 2.7 |
| 200 | 0.1 | 1.3 |

The method was published in 1981 and had a bad name for its large errors. In 1997 Richard Hartley showed that this one step repairs it.

## Explanation

The order matters. The rank is lowered while the points are still small and centered. After $B^\top \hat F A$, the nine numbers differ by factors of a million, and "the nearest matrix of rank 2" would then mean: leave the large numbers alone and spoil the small ones.

`rows` is the outer product with `q` first. The other way around, one finds the transpose of $F$, which is the matrix for the photos in the other order. Nothing crashes, and the sum of squares is as small as before. Only the lines are wrong.

$F$ has nine numbers. The scale is free, and the rank takes away one more, so seven are left, and seven pairs are enough for a harder method that solves an equation of third degree. Programs like it because they must guess: among the pairs from a program, many are wrong. So one draws seven or eight at random, computes $F$, counts how many of the others have a small `line_distance`, and does it again some hundred times.

If $K$ is known, $F$ gives the *essential matrix* $E = K^\top F K$, and from it the rotation and the direction of the shift. Then [the points themselves](mvg-triangulation) can be found. How long the shift is, no photo tells: a small church near by looks like a large one far away.

There is a case in which the method fails without any noise. If all points lie on one plane, many different matrices fit equally well.

## Afterwards

<details>
<summary>What does the fundamental matrix tell you about a point in the first picture?</summary>

On which line its partner lies in the second picture: $F \tilde x_1$ gives the three numbers of that line. Where on the line, it does not say. That depends on the depth.

</details>

<details>
<summary>Why must F have rank 2?</summary>

All lines in the second picture go through the point where the first camera would be seen. This holds only if some $\tilde x_1$ gives no line at all, and that means that $F$ takes a vector to 0.

</details>

<details>
<summary>What did Hartley change about the eight-point algorithm, and why does it help?</summary>

He moved and scaled the points of each picture first, to the mean 0 and the mean distance $\sqrt 2$. In pixels, the columns of the system differ by factors up to a million, and the noise of the large ones hides what the small ones say.

</details>
