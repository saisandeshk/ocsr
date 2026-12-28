---
name: support-vector-machines-margin-maximization
title: The widest street between two groups (margin)
tags: [classification, svm, geometry]
difficulty: Advanced
---

## Statement

Two groups of points in the plane, and many lines that separate them. A new point will lie near the old ones, but not exactly there. So the best line is the one with the most room on both sides: the middle of the widest empty street between the groups.

Turn a street by hand. It runs at a right angle to a direction $u$ of length 1. Along $u$, each point has the position $u \cdot x$. The street begins at the last point of class $-1$ and ends at the first one of class $1$:

$$\text{width}(u) = \min_{y_i = 1} u \cdot x_i \;-\; \max_{y_i = -1} u \cdot x_i$$

How many directions must be tried? Fewer than one would think. The widest street is always held in one of two ways:

- by one point on each side, and then $u$ points from one to the other, or
- by two points of the same class on one side and one on the other, and then $u$ is perpendicular to the line through the two.

So the pairs of points give all candidates.

`X` is $(N, 2)$, and `y` is $(N,)$ with $-1$ and $1$.

- `street(X, y, w)` takes a direction `w`, $(2,)$, of *any* length above 0. It returns the pair `(width, b)` of floats. With $u = w / \lVert w \rVert$, $b$ is the number for which $u \cdot x + b = 0$ is the middle of the street.
- `widest_street(X, y)` returns `(u, b, width)` for the widest one, with `u` of length 1.

### Example

Three points of each class. The widest street is held by three of the six. The other three could move about, or be absent.

```python
X = np.array([[1, 1], [2, 0.5], [0, 3], [4, 3], [5, 4.5], [3, 5]])
y = np.array([-1, -1, -1, 1, 1, 1])
for w in ([1.0, 0.0], [1.0, 1.0]):
    print(w, np.round(street(X, y, np.array(w)), 2))
u, b, width = widest_street(X, y)
print(u.round(2), round(b, 2), round(width, 2))
print((y * (X @ u + b)).round(2), "distances from the middle")
```

```text output
[1.0, 0.0] [ 1.  -2.5]
[1.0, 1.0] [ 2.83 -3.54]
[0.78 0.62] -3.44 3.12
[2.03 1.56 1.56 1.56 3.28 2.03] distances from the middle
```

### Rules

- Both classes occur, and no point occurs twice. The width is negative if the groups overlap along the direction.
- If no line separates the groups, `widest_street` returns the candidate with the largest width all the same, which is then negative or 0.
- If several candidates are equally wide, any of them is right.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the middle</summary>

If the street goes from the position 2 to the position 6, its middle is at 4. Which $b$ makes $u \cdot x + b$ equal to 0 there?

</details>

<details>
<summary>Hint 2: both signs</summary>

For two points of the same class with the difference $(d_1, d_2)$, the vector $(-d_2, d_1)$ is perpendicular to it. So is $(d_2, -d_1)$, and only one of them points from class $-1$ to class $1$. You need not think about which one: a wrong one has a negative width.

</details>

## Theory

### Why two or three points are enough

Put a rubber band around each group. The widest street is as wide as the shortest distance between the two bands. The shortest connection of two bands ends at a corner of one of them. On the other band, it ends at a corner as well, or somewhere on an edge, and then it stands at a right angle on this edge. The corners are points of the data, and an edge is a line between two of them. These are the two cases.

### From the width to the usual formula

A support vector machine writes the line as $w \cdot x + b = 0$ with a $w$ of any length, and chooses the length so that the edges of the street have the scores $-1$ and $1$. Two points with a difference of 2 in the score are $2 / \lVert w \rVert$ apart in space. So the widest street has the *shortest* $w$, and the task becomes

$$\min_{w, b}\; \frac{1}{2} \lVert w \rVert^2 \quad \text{with} \quad y_i (w \cdot x_i + b) \ge 1 \;\text{ for all } i$$

This form works in any number of dimensions, where one can no longer go through all pairs.

## Explanation

The points that touch the street are the *support vectors*. They hold it like posts. All other points could be deleted, and the result would be the same. A [logistic regression](classification-training-loop) is different: there, every point pulls a little, however far away it is.

The length of `w` must not matter for the width. If you forget to divide by it, a direction that is written with larger numbers seems to be better, and the search takes the pair of points that lie farthest apart.

In practice the groups overlap, and there is no street at all. Then one lets some points stand in the street and makes them pay for it: that is the [hinge loss](problem-55-linear-svm-hinge-loss). `SVC` in scikit-learn solves this problem, and with a very large `C` it returns the street of this page.

## Afterwards

<details>
<summary>How many points hold the widest street in the plane, and how?</summary>

Two or three. One on each side, and the street is perpendicular to their connection. Or two on one side, along whose connection it runs, and one on the other.

</details>

<details>
<summary>Why does a support vector machine look for the shortest $w$?</summary>

The edges of the street have the scores $-1$ and $1$, so it is $2 / \lVert w \rVert$ wide. The shortest $w$ gives the widest street.

</details>

<details>
<summary>What happens to the line if a point far behind the street is deleted?</summary>

Nothing. Only the points that touch the street hold it.

</details>
