---
name: unsupervised-kmeans-assignment
title: To the nearest center (k-means, first half)
tags: [machine-learning, clustering, broadcasting]
difficulty: Beginner
---

## Statement

Customers, songs, colors in a picture: often there are groups in the data, but nobody has written down which. *K-means* finds $K$ of them. It guesses $K$ centers and then repeats two steps: every point goes to its nearest center, and every center moves into the middle of its points. This is the first step.

Write `kmeans_assign(input, centroids)`. `input` has the shape $(N, D)$, one point in each row, and `centroids` $(K, D)$. Return for each point the index of the nearest center, as an array $(N,)$ of whole numbers. *Nearest* means the smallest straight-line distance.

### Example

Two centers at 0 and at 10. The point 5 is equally far from both and goes to the first one.

```python
points = np.array([[1.0], [4.0], [5.0], [9.0], [70.0]])
print(kmeans_assign(points, np.array([[0.0], [10.0]])))
centers = np.array([[0.0, 0.0], [5.0, 5.0], [0.0, 4.0]])
print(kmeans_assign(np.array([[0.0, 3.0], [6.0, 4.0]]), centers))
```

```text output
[0 0 0 1 1]
[2 1]
```

### Rules

- If several centers are equally near, take the one with the lowest index.
- Compute all $N \cdot K$ distances without a loop in Python. With 200,000 points this makes the difference between a second and a minute.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: every point minus every center</summary>

You want a difference for each pair, an array $(N, K, D)$. Two arrays of the shapes $(N, 1, D)$ and $(1, K, D)$ line up to exactly this. How do you add an axis of length 1?

</details>

<details>
<summary>Hint 2: from differences to distances</summary>

Square, and add up over the features. Do you need the root, if you only want to know which distance is the smallest?

</details>

## Theory

### Without the root

The root grows with what is under it: if one squared distance is smaller than another, so is its root. For the question "which is nearest?" it changes nothing, and you can leave it out. This saves time, and it keeps the numbers exact when the coordinates are whole.

### What the assignment draws

Between two centers, the border is the line of all points that are equally far from both: a straight line through the middle, at a right angle to the connection of the two. So the groups of k-means always have straight borders and no holes. Rings, or two crescents that hold each other, are cut to pieces by it, however long it runs.

## Explanation

`input[:, None]` adds the axis, and NumPy stretches the rest. The difference takes $N \cdot K \cdot D$ numbers of memory. With a million points, a hundred centers and fifty features that is 40 gigabytes. Then one takes the points in pieces, or multiplies out the square:

$$\lVert x - c \rVert^2 = \lVert x \rVert^2 - 2\, x \cdot c + \lVert c \rVert^2$$

The middle term for all pairs is one matrix product $X C^\top$, and only $(N, K)$ numbers have to be kept. Libraries do it this way.

`argmin` returns the first of several smallest values, which is the rule for a draw.

## Afterwards

<details>
<summary>Why can k-means compare squared distances and leave out the root?</summary>

The root does not change which of two numbers is larger. The nearest center is the same one.

</details>

<details>
<summary>What shapes do the points and the centers need, so that NumPy subtracts every center from every point?</summary>

$(N, 1, D)$ and $(1, K, D)$. The result is $(N, K, D)$.

</details>

<details>
<summary>What kind of groups can k-means not find?</summary>

Groups that no straight border separates, such as a ring around another group.

</details>
