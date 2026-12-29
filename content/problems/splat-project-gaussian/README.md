---
name: splat-project-gaussian
title: The shadow of a soft ball (projecting a 3D Gaussian)
tags: [computer vision, rendering, gaussian splatting]
difficulty: Advanced
---

## Statement

Gaussian splatting describes a scene by some millions of soft, stretched spots that float in space. Drawing them is much faster than [asking along rays](nerf-volume-rendering), because each spot can be turned into a flat ellipse in the picture by one formula. You will write this formula.

A spot has a middle $\mu$ and a covariance $\Sigma$ of $3 \times 3$ numbers. To keep $\Sigma$ valid while it is learned, it is stored in two parts: three sizes $s$ along the spot's own axes, and a rotation as a quaternion $q = (w, x, y, z)$. With the rotation matrix $Q$ of $q$,

$$\Sigma = Q\,\mathrm{diag}(s_1^2, s_2^2, s_3^2)\,Q^\top$$

$$Q = \begin{pmatrix} 1 - 2(y^2 + z^2) & 2(xy - wz) & 2(xz + wy) \\ 2(xy + wz) & 1 - 2(x^2 + z^2) & 2(yz - wx) \\ 2(xz - wy) & 2(yz + wx) & 1 - 2(x^2 + y^2) \end{pmatrix}$$

This $Q$ holds for a quaternion of length 1.

The [camera](mvg-pinhole-camera) $K, R, t$ takes a point of the world to $m = R\mu + t$ and then to the pixel $(u, v)$, with a division by the depth. A division does not turn a Gaussian into a Gaussian. But near the middle of a small spot it is almost a linear map $J$, the matrix of its derivatives, and a linear map does. So in the picture

$$J = \frac{\partial (u, v)}{\partial m}, \qquad \Sigma' = J\,R\,\Sigma\,R^\top J^\top$$

Write two functions.

- `covariance(quaternions, sizes)`: from `(N, 4)` and `(N, 3)` to the matrices $\Sigma$, `(N, 3, 3)`.
- `flatten(means, covs, K, R, t)`: from the middles `(N, 3)` and the covariances `(N, 3, 3)` in the world to two arrays: the middles in pixels, `(N, 2)`, and the covariances $\Sigma'$ in pixels, `(N, 2, 2)`.

### Example

A ball of the size 0.1, once in the middle of the picture and once at the side, both 4 m in front of the camera. The roots of the diagonal are the width and the height in pixels.

```python
K = np.array([[400.0, 0, 320], [0, 400, 240], [0, 0, 1]])
ball = covariance(np.array([[1.0, 0, 0, 0]] * 2), np.full((2, 3), 0.1))
means = np.array([[0.0, 0, 4], [3, 0, 4]])
pixels, flat = flatten(means, ball, K, np.eye(3), np.zeros(3))
print(pixels)
print(np.sqrt([np.diag(c) for c in flat]).round(2))
```

```text output
[[320. 240.]
 [620. 240.]]
[[10.  10. ]
 [12.5 10. ]]
```

At the side, a ball is no longer round. It is a quarter wider than high. That is no mistake: from the right distance, one looks at the edge of a photo at an angle, and the ellipse looks round again.

### Rules

- The quaternions may have any length above 0. Divide each by its length first.
- $K$ has the last row 0, 0, 1. It need not have two equal focal lengths.
- All middles lie in front of the camera. Nothing has to be checked.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the derivatives of a quotient</summary>

For $u = f_x\,m_1/m_3 + c_x$: how does $u$ change with $m_1$, with $m_2$, and with $m_3$? The same for $v$. That is a matrix of $2 \times 3$ numbers for each spot.

</details>

<details>
<summary>Hint 2: a root of the covariance</summary>

$Q\,\mathrm{diag}(s^2)\,Q^\top$ is $M M^\top$ with $M = Q\,\mathrm{diag}(s)$. A diagonal matrix on the right side scales the columns. In NumPy, that is a product with an array of the shape `(N, 1, 3)`.

</details>

<details>
<summary>Hint 3: many matrices at once</summary>

`@` multiplies the last two axes and goes through the first one. The transpose of each single matrix is `M.transpose(0, 2, 1)`, and not `M.T`.

</details>

## Theory

### Why a linear map keeps a Gaussian

Let $x$ be random with the mean $\mu$ and the covariance $\Sigma$, and $y = Jx + b$. The mean of $y$ is $J\mu + b$. Its covariance is the mean of

$$(y - \bar y)(y - \bar y)^\top = J\,(x - \mu)(x - \mu)^\top J^\top$$

and $J$ can be taken out of the mean on both sides: $J \Sigma J^\top$. And every sum of Gaussian numbers is Gaussian again, so nothing else is needed to describe $y$. The shift $b$ is gone. The place of the spot still matters, because $J$ is taken at its middle $m$.

### Why the ball gets wider

With $f_x = f_y = f$, the first row of $J$ is $\frac{f}{m_3}\,(1,\ 0,\ -m_1/m_3)$. For a ball of the size $s$, the width in pixels is $s$ times the length of this row:

$$\frac{f s}{m_3}\sqrt{1 + (m_1/m_3)^2}$$

For $m_1 = 3$ and $m_3 = 4$ the root is $1.25$. The third entry says that the ball's extent in *depth* shows as well, because at the side one sees a thing at an angle.

## Explanation

The two rows of $J$ are written as one formula. With the pixel $p = (u, v)$, the derivative of $(K m)_{1,2} / m_3$ is

$$J = \frac{1}{m_3}\Bigl(K_{1,2} - \bigl(0 \;\; 0 \;\; p\bigr)\Bigr)$$

where $K_{1,2}$ are the first two rows of $K$. So the pixels that were computed anyway are subtracted from the third column, and the middle of the picture cancels by itself.

Why is a spot stored as sizes and a quaternion? A covariance must not have negative eigenvalues. If a program learned its numbers directly, a step of the gradient could make one negative, and the spot would mean nothing. With $M M^\top$, any numbers give a valid matrix. The quaternion is divided by its length for the same reason: the step may make it longer, and it is still a rotation.

Real programs store the logarithm of the sizes, so that they stay above 0. They also throw away spots that come close to the camera. There, the division bends strongly within a single spot, and the linear map is far from the truth.

What is left is to [lay the ellipses over each other](splat-draw-picture).

## Afterwards

<details>
<summary>A random vector has the covariance Σ. What is the covariance of J x + b?</summary>

$J \Sigma J^\top$. The shift $b$ plays no part.

</details>

<details>
<summary>Why does splatting use the derivative of the projection?</summary>

The projection divides by the depth, and that does not turn a Gaussian into a Gaussian. Close to the middle of a small spot it is almost linear, and a linear map does.

</details>

<details>
<summary>Why is a spot stored as three sizes and a quaternion, and not as its covariance?</summary>

A step of the learning could turn the numbers of a covariance into a matrix with a negative eigenvalue. Any sizes and any quaternion give a valid covariance.

</details>
