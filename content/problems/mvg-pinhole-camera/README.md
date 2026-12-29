---
name: mvg-pinhole-camera
title: Where does this point land in the picture? (pinhole camera)
tags: [computer vision, geometry, camera]
difficulty: Intermediate
---

## Statement

Whoever draws a virtual chair into a photo, or asks how far away a car is, has to know which pixel shows which place in the world. For a camera, three things answer that. The rotation $R$ and the shift $t$ say how the world lies as seen from the camera. The matrix $K$ says how the lens and the sensor turn that into pixels:

$$x_c = R\,x + t, \qquad K = \begin{pmatrix} f_x & s & c_x \\ 0 & f_y & c_y \\ 0 & 0 & 1 \end{pmatrix}, \qquad \begin{pmatrix} u' \\ v' \\ w \end{pmatrix} = K x_c, \qquad u = \frac{u'}{w}, \quad v = \frac{v'}{w}$$

In $x_c$, the first number points to the right, the second one down, and the third one forward. The third one is the *depth*. $f_x$ and $f_y$ are the focal length in pixels, $(c_x, c_y)$ is the pixel in the middle, and $s$ is 0 in nearly every camera.

Write two functions.

- `project(K, R, t, points)` takes points of the world, `(N, 3)`, and returns two arrays: their pixels $(u, v)$, `(N, 2)`, and their depths, `(N,)`.
- `rays(K, R, t, pixels)` goes the other way. A pixel `(N, 2)` does not say how far away the thing is that it shows. It only says on which line it lies. Return where the camera stands in the world, `(3,)`, and for each pixel the direction in the world in which it looks, `(N, 3)`, each of length 1.

### Example

Two lamps, the second one twice as far away and twice as large. The third point lies behind the camera. Then the camera is turned and moved.

```python
K = np.array([[800.0, 0, 320], [0, 800, 240], [0, 0, 1]])
points = np.array([[1.0, -0.5, 4], [2, -1, 8], [1, -0.5, -4]])
pixels, depth = project(K, np.eye(3), np.zeros(3), points)
print(pixels)
print(depth)

R = np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]])
place, directions = rays(K, R, np.array([0.0, 0, 3]), np.array([[320.0, 240]]))
print(place + 0.0, directions)
```

```text output
[[520. 140.]
 [520. 140.]
 [ nan  nan]]
[ 4.  8. -4.]
[-3.  0.  0.] [[1. 0. 0.]]
```

Both lamps land on the same pixel. No single picture can tell them apart. The second camera has $t = (0, 0, 3)$, but it stands at $(-3, 0, 0)$ and looks along the first axis of the world.

### Rules

- A point whose depth is 0 or less is not in the picture. Its two pixel numbers are `nan`. Its depth is returned as it is.
- A pixel may lie outside of the sensor, or have negative numbers. That is not checked.
- $K$ has the form above, with a last row of 0, 0, 1. $R$ is a rotation.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: many points at once</summary>

$R x + t$ is for one column. The points are rows. What does `points @ R.T` give for each row?

</details>

<details>
<summary>Hint 2: where does the camera stand?</summary>

The camera is the point that lies at 0 as seen from itself. For which $x$ is $R x + t = 0$? The inverse of a rotation is its transpose.

</details>

<details>
<summary>Hint 3: back from a pixel</summary>

Put a 1 behind each pixel and undo $K$ with `np.linalg.solve`. That gives a direction as the camera sees it. A direction has no place, so on the way to the world it is turned, but not shifted.

</details>

## Theory

### Why one divides by the depth

Look at the scene from the side. A point lies $y$ below the axis of the camera, at the depth $z$. The picture is a plane at the distance $f$. The line from the point to the camera crosses it at the height $v$. The small triangle with the sides $v$ and $f$ and the large one with $y$ and $z$ have the same angles, so

$$\frac{v}{f} = \frac{y}{z} \quad\Rightarrow\quad v = f\,\frac{y}{z}$$

This division is all there is to perspective. It makes far things small, and lets the two rails of a track meet. It is also why the depth is lost: $(x, y, z)$ and $(2x, 2y, 2z)$ have the same quotients.

A matrix alone cannot divide. That is the reason for the third number $w$: the matrix puts the depth there, and the division comes at the very end.

## Explanation

The mask `front` comes before the division, and not only to avoid a division by 0. For a point behind the camera the formula gives finite numbers, and they look right: $(1, -0.5, -4)$ lands at $(120, 340)$, well inside of the picture. A renderer that forgets the check draws what is behind it, upside down.

Two mistakes are frequent with $R$ and $t$. The first is to take $t$ for the place of the camera. It is the place of the world's origin as the camera sees it, and the camera stands at $-R^\top t$. The second is to mix up $R$ and its transpose. Some programs store "world to camera", as here, and others "camera to world". With a camera that is hardly turned, both look nearly right. If your points fly away as soon as the camera turns, look there first.

`directions @ R` is $R^\top d$ for each row $d$. A renderer like NeRF begins with these rays: it asks [what lies along each of them](nerf-volume-rendering).

A real lens also bends straight lines, most of all near the edges. OpenCV's `projectPoints` moves the quotients $x/z$ and $y/z$ a little before $K$ is applied, with a few numbers that were measured for the lens.

## Afterwards

<details>
<summary>Why can one picture not tell how far away something is?</summary>

All points on the line through the camera and the pixel land on the same pixel. Something twice as far away and twice as large looks the same.

</details>

<details>
<summary>A camera has the rotation R and the shift t, as in R x + t. Where does it stand?</summary>

At $-R^\top t$. That is the point that the camera itself sees at 0. The shift $t$ is where the origin of the world lies as seen from the camera.

</details>

<details>
<summary>What goes wrong if points behind the camera are not taken out before the division?</summary>

They get pixels that look right, mirrored through the middle, and things behind the camera appear in the picture.

</details>
