---
name: mvg-homography
title: Straighten a page that was photographed at an angle (homography)
tags: [computer vision, geometry, least squares]
difficulty: Advanced
---

## Statement

Every phone can do it: photograph a page from the side, tap its four corners, and get it back as a clean rectangle. The same tool puts an advertisement on the board of a stadium and joins photos to a panorama.

Between two pictures of the same flat thing there is always a *homography*, a matrix $H$ of $3 \times 3$ numbers. It takes the point $(x, y)$ to

$$x' = \frac{h_{11}x + h_{12}y + h_{13}}{h_{31}x + h_{32}y + h_{33}}, \qquad y' = \frac{h_{21}x + h_{22}y + h_{23}}{h_{31}x + h_{32}y + h_{33}}$$

Write two functions.

- `apply(H, points)` moves points `(N, 2)` in this way and returns `(N, 2)`.
- `homography(src, dst)` finds the matrix `(3, 3)` from $N \ge 4$ pairs of points, both `(N, 2)`, where `src[i]` belongs to `dst[i]`.

Multiply the first formula by its denominator, and it becomes linear in the nine unknown numbers. The second one does too. So each pair gives two rows of a matrix $M$, `(2N, 9)`:

$$\begin{pmatrix} x & y & 1 & 0 & 0 & 0 & -x'x & -x'y & -x' \\ 0 & 0 & 0 & x & y & 1 & -y'x & -y'y & -y' \end{pmatrix} h = 0$$

The answer is the $h$ of length 1 for which $\lVert M h \rVert$ is smallest: the last right singular vector of $M$.

Before that, move and scale the points of `src` so that their mean is 0 and their mean distance from it is $\sqrt 2$. Do the same with `dst`, with a shift and a scale of its own. If $A$ and $B$ are the two matrices that do this, and $\hat H$ is what you find for the moved points, then $H = B^{-1} \hat H A$.

### Example

A page of 210 by 297 mm, photographed from below its lower edge. Which pixel shows the middle of the page?

```python
photo = np.array([[700.0, 400], [1300, 400], [1800, 1600], [200, 1600]])
page = np.array([[0.0, 0], [210, 0], [210, 297], [0, 297]])
H = homography(photo, page)
print(apply(H, photo).round(6) + 0.0)
print(apply(np.linalg.inv(H), np.array([[105, 148.5]])).round(1))
print(photo.mean(axis=0), apply(H, photo.mean(axis=0)[None]).round(1))
```

```text output
[[  0.   0.]
 [210.   0.]
 [210. 297.]
 [  0. 297.]]
[[1000.   727.3]]
[1000. 1000.] [[105. 216.]]
```

The mean of the four corners in the photo is 273 pixels below the middle of the page. The true middle is where the two diagonals cross, because straight lines stay straight, and lengths do not stay equal.

### Rules

- Divide the result by its number at the lower right, so that `H[2, 2]` is 1. You may assume that this number is not 0.
- With more than four pairs, all of them count alike. Nobody looks for wrong pairs.
- Fewer than four pairs raise a `ValueError`. You may assume that no three of the points lie on one line if there are only four.
- `apply` must work for a matrix whose lower right number is not 1.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: why the singular vector?</summary>

$h = 0$ solves all equations and says nothing. So one asks for a length of 1. Which vector of length 1 is made shortest by a matrix? `np.linalg.svd` returns the right singular vectors as the rows of its third result, the one with the largest value first.

</details>

<details>
<summary>Hint 2: the matrix that moves the points</summary>

With the mean $(m_x, m_y)$ and the scale $s$, it takes $x$ to $s(x - m_x)$. Where does $-s\,m_x$ stand in a matrix of $3 \times 3$ numbers? With this matrix, `apply` does the moving as well.

</details>

<details>
<summary>Hint 3: the rows without a loop</summary>

Let `p` be the points with a column of ones, `(N, 3)`, and `u` the first numbers of the partners as a column, `(N, 1)`. Then `p`, a block of zeros and `-u * p`, side by side, are the first rows of all pairs.

</details>

## Theory

### Why four pairs are enough

$H$ has nine numbers, but $2H$ moves every point to the same place as $H$, because the factor cancels in the fraction. So there are eight unknowns. Each pair gives two equations, and four pairs give eight.

### Why a plane gives such a matrix

Lay the world's axes into the page, so that its third number is 0 for all points of it. The [camera](mvg-pinhole-camera) computes $K(Rx + t)$ and then divides. Of $R$, only the first two columns are multiplied by something else than 0. So what is left is a matrix of $3 \times 3$ numbers, made of these two columns, $t$ and $K$. The way from one picture to the page and on to a second picture is a product of two such matrices.

It holds for a plane only, or if the camera turns without moving. For a scene with depth, near things move more than far ones, and no homography fits.

## Explanation

The work is done by the SVD, and the preparation by `centered`. Without it, the columns of $M$ have very different sizes: a product like $x'x$ is about a million, and next to it stands a 1. For the page above, the condition number of $M$ (its largest singular value divided by the smallest one that is not 0) is 1.8 million, and with the moved points it is 3.8.

What does that change? With exact points hardly anything. With noisy ones, the SVD makes the errors of all rows small together, and what an error in a row *means* depends on the scale. After the moving, all rows weigh about the same. For a homography of many well spread points the gain is small. For the [fundamental matrix](mvg-eight-point) it is the difference between a method that works and one that does not.

What the SVD makes small is $\lVert M h \rVert$, and that is no distance in the picture. OpenCV's `findHomography` takes this result as a start and then makes the distances in pixels small, step by step. It can also look for wrong pairs: it takes four pairs at random, counts how many of the others agree, and repeats that (RANSAC).

To straighten the whole picture, one goes backwards: for each pixel of the clean page, $H^{-1}$ says where to look in the photo. The other way around, some pixels of the page would be hit twice, and others never.

## Afterwards

<details>
<summary>How many pairs of points does a homography need, and why?</summary>

Four. The matrix has nine numbers, and a common factor changes nothing, so eight are unknown. Each pair gives two equations.

</details>

<details>
<summary>When is there a homography between two pictures of the same scene?</summary>

If the scene is flat, or if the camera has only turned and not moved. Otherwise near things move more than far ones.

</details>

<details>
<summary>Why does one move and scale the points before solving for the matrix?</summary>

In pixels, some columns of the system are a million times larger than others. Then rounding and noise do not count alike in all equations. With a mean of 0 and a mean distance of the root of 2, all columns have about the same size.

</details>
