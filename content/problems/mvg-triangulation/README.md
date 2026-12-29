---
name: mvg-triangulation
title: How far away is it? Ask a second camera (triangulation)
tags: [computer vision, geometry, stereo]
difficulty: Advanced
---

## Statement

One picture does not say how far away a thing is. Two pictures from different places do: from each camera a line goes out through the pixel, and the thing is where the lines meet. Robots, cars and every program that makes a 3D model from photos measure depth in this way.

Real pixels are a little wrong, and lines in space that are a little wrong do not meet at all. So one looks for the point that fits best.

A camera is given here as one matrix $P = K\,[R \mid t]$ of $3 \times 4$ numbers. With $\tilde X = (x, y, z, 1)$ and the rows $p_1, p_2, p_3$ of $P$, the pixel is

$$u = \frac{p_1 \tilde X}{p_3 \tilde X}, \qquad v = \frac{p_2 \tilde X}{p_3 \tilde X} \qquad\Rightarrow\qquad (u\,p_3 - p_1)\,\tilde X = 0, \quad (v\,p_3 - p_2)\,\tilde X = 0$$

Each camera that sees the point gives two such rows. Put them below each other. The last right singular vector $(a, b, c, d)$ of this matrix makes the sum of the squares smallest among all vectors of length 1, and the point is $(a/d, b/d, c/d)$.

Write two functions.

- `triangulate(cameras, pixels)`: `cameras` is `(M, 3, 4)`, and `pixels` is `(M, N, 2)`, the place of each of the $N$ points in each of the $M$ pictures. Return the points, `(N, 3)`.
- `errors(cameras, points, pixels)`: how far the pixel at which a camera *should* see a point lies from the one at which it does. The distances are in pixels, `(M, N)`.

### Example

Two cameras 0.2 m apart look at three points straight ahead, 2, 8 and 32 m away. In the right picture, each point was found one pixel too far to the right. The third camera is 0.2 m below the first one, and its pixels are correct.

```python
K = np.array([[800.0, 0, 320], [0, 800, 240], [0, 0, 1]])


def camera(x, y):
    return K @ np.array([[1.0, 0, 0, -x], [0, 1, 0, -y], [0, 0, 1, 0]])


cameras = np.array([camera(0, 0), camera(0.2, 0), camera(0, 0.2)])
left = [[320.0, 240], [320, 240], [320, 240]]
right = [[241.0, 240], [301, 240], [316, 240]]
below = [[320.0, 160], [320, 220], [320, 235]]
pixels = np.array([left, right, below])

two = triangulate(cameras[:2], pixels[:2])
print(two[:, 2].round(2), errors(cameras[:2], two, pixels[:2]).max().round(6))
three = triangulate(cameras, pixels)
print(three[:, 2].round(2), errors(cameras, three, pixels).max().round(2))
```

```text output
[ 2.03  8.42 40.  ] 0.0
[ 2.01  8.21 35.56] 0.37
```

The same mistake of one pixel costs 3 cm at 2 m, and 8 m at 32 m. And the two cameras do not notice it: their error is 0. Only the third one disagrees.

### Rules

- A point that a camera does not see has `nan` for its pixel. This camera then says nothing about this point. Its error is `nan`.
- A point that fewer than two cameras see becomes three times `nan`.
- The rows are used as they stand above. They are not scaled.
- Whether a point lies behind a camera is not checked.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one point first</summary>

Write it for one point with a loop over the cameras: a list of rows, two for each camera that sees it, and one `np.linalg.svd`. That is a good solution, and the loop over the points goes around it.

</details>

<details>
<summary>Hint 2: without loops</summary>

`np.linalg.svd` takes a stack `(N, 2M, 4)` and solves all points at once. But every point must then have equally many rows. What does a row of four zeros change in the sum of the squares?

</details>

<details>
<summary>Hint 3: the errors</summary>

Give each point a 1 as its fourth number, multiply by each camera, and divide by the third number of the result. A `nan` in the pixels gives a `nan` in the distance by itself.

</details>

## Theory

### Why far things are so uncertain

Take two cameras side by side, at the distance $b$, with the focal length $f$ in pixels. A point at the depth $z$ moves between the two pictures by the *disparity*

$$d = \frac{f\,b}{z} \qquad\Leftrightarrow\qquad z = \frac{f\,b}{d}$$

How much does $z$ change if $d$ is wrong by a small $\varepsilon$? The derivative of $fb/d$ is $-fb/d^2$, and with $d = fb/z$ this is

$$|\Delta z| \approx \frac{z^2}{f\,b}\,\varepsilon$$

Four times as far is sixteen times as uncertain. At 32 m the disparity is 5 pixels, and one of them is already a fifth.

What helps is a larger distance $b$ between the cameras. But then the pictures differ more, and it is harder to find the same point in both.

### Why two cameras do not notice

A pixel has two numbers, and two cameras give four, for the three unknown numbers of the point. Only one is left to check anything. For two cameras side by side, this check is that both see the point at the same *height*. A mistake to the left or right passes it, and gives a perfect point at the wrong depth.

## Explanation

Points that are not seen get rows of zeros. A row of zeros adds 0 to the sum of the squares whatever the vector is, so it is as if the row were not there, and all points have a matrix of the same shape.

The sum that becomes smallest here has no meaning in pixels. Each row is the error in pixels *times the depth* $p_3 \tilde X$, so far cameras count more than near ones. That is why `errors` is a function of its own. Large programs such as COLMAP take this result as the start, and then move all points and all cameras until the sum of the squares of `errors` is as small as possible. This last step is called *bundle adjustment*.

A point also needs two lines that differ enough in their direction. If the angle between them is less than a degree or two, such programs throw the point away, however small its errors are.

## Afterwards

<details>
<summary>How does the uncertainty of the depth grow with the distance, for two cameras side by side?</summary>

With its square: $\Delta z \approx z^2 \varepsilon / (f b)$. Twice as far is four times as uncertain.

</details>

<details>
<summary>What do you gain from a third camera, besides more accuracy?</summary>

A check. Two cameras can agree perfectly on a wrong point if the mistake lies along the line on which the point must be. A third one from another direction does not agree.

</details>

<details>
<summary>What does bundle adjustment make small?</summary>

The sum of the squared distances in pixels between where each camera should see each point and where it does. It moves the points and the cameras for that, all together.

</details>
