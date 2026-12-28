---
name: vision-vit-cls-position-embedding
title: A larger picture than in training
tags: [vision, transformers, interpolation]
difficulty: Advanced
---

## Statement

For attention, the [patches](vision-vit-patchify) of a picture are a set without an order. So a model learns a vector for each place in the grid and adds it to the patch that stands there. A model for pictures of 224 by 224 pixels has learned 14 by 14 such vectors. Now it gets a picture of 384 by 384, and its grid has 24 by 24 places. Training again would be expensive. But the vectors of neighboring places are similar, so one can stretch the small grid to the larger one, like a picture that is enlarged.

- `resize(grid, height, width)` takes a grid of vectors $(h, w, D)$ and returns one of the shape (`height`, `width`, $D$).

  Place $i$ of the new rows lies at the position $x$ in the old ones:

$$x = \left(i + \tfrac12\right) \cdot \frac{h}{\text{height}} - \tfrac12$$

  A negative $x$ becomes 0, and one above $h - 1$ becomes $h - 1$. The new vector is a mix of the two old rows around $x$: with $x = 3.25$, three quarters of row 3 and one quarter of row 4. The columns work in the same way, and both are combined: first one direction, then the other.

- `stretch_positions(positions, old, new)` does it for a whole model. `positions` is $(1 + h w, D)$. Its first row belongs to an extra token that stands in front of the patches and has no place in the picture. It stays as it is. The others are the grid, in the order of reading. `old` and `new` are pairs of rows and columns. The result is $(1 + \text{rows} \cdot \text{columns}, D)$ for the new grid.

### Example

One row of three places with one number each becomes six, and then two. Then a model with a grid of 2 by 2 gets a larger one.

```python
row = np.array([0.0, 10.0, 20.0]).reshape(1, 3, 1)
print(resize(row, 1, 6).ravel().round(1))
print(resize(row, 1, 2).ravel().round(1))
positions = np.array([[99.0], [0.0], [1.0], [2.0], [3.0]])
larger = stretch_positions(positions, (2, 2), (3, 4))
print(larger[0], larger[1:].reshape(3, 4).round(2), sep="\n")
```

```text output
[ 0.   2.5  7.5 12.5 17.5 20. ]
[ 2.5 17.5]
[99.]
[[0.   0.25 0.75 1.  ]
 [1.   1.25 1.75 2.  ]
 [2.   2.25 2.75 3.  ]]
```

### Rules

- The numbers are floats. The new grid can be larger or smaller than the old one, also in only one direction.
- With the same size, the result equals the input.
- `grid` and `positions` are not changed.

### Hints

<details>
<summary>Hint 1: one direction at a time</summary>

Write a function that resizes the first axis only. For the second axis, swap the two axes, call it again and swap back.

</details>

<details>
<summary>Hint 2: two neighbors and a share</summary>

For all new places at once: the lower neighbor is $x$ rounded down, the upper one is the next, but at most the last. How large is the share of the upper one?

</details>

<details>
<summary>Hint 3: shares and vectors</summary>

The shares have the shape (`height`,), and the rows that they belong to (`height`, $w$, $D$). To multiply them, the shares need two more axes of length 1.

</details>

## Theory

### Why the halves are there

Each place stands for a small square, and its vector belongs to the *middle* of it. Place 0 of three has its middle at $\frac16$ of the width, place 0 of six at $\frac1{12}$. The formula compares these middles. In units of old places, that is $(i + \frac12) \cdot \frac{h}{\text{height}}$, and the $\frac12$ at the end is taken off because the old place 0 has its middle at $\frac12$ too.

Without the halves, the new grid would be moved a little to one side. For positions this means that the model believes each patch to be a bit further up and to the left than it is.

At the border, a new middle can lie further out than the outermost old one. There is nothing to mix there, so the vector at the edge is taken.

### Why it works at all

After the training, the vectors of neighboring places are nearly the same, although nobody asked for that: patches next to each other mostly show the same thing, so it pays to describe their places similarly. A mix of two neighbors is a sensible vector for a place between them. After stretching, the model is a little worse than on pictures of the old size, and a short training on large pictures repairs that.

## Explanation

The extra token is the trap. If it is stretched along with the others, everything moves by one place, and the shapes may even fit.

In PyTorch this is `F.interpolate(grid, size=(rows, columns), mode="bilinear", align_corners=False)`, with the $D$ numbers as channels in front. Many models use `"bicubic"`, which looks at four neighbors in each direction and is smoother.

Newer models avoid the problem: they [rotate](seq-embeddings-rope) queries and keys by an angle that follows from the row and the column. No table has to be stretched then.

## Afterwards

<details>
<summary>Why can the position vectors of a vision transformer be stretched for larger pictures?</summary>

Neighboring places have learned similar vectors. A mix of two neighbors fits a place between them.

</details>

<details>
<summary>What has to be left out when the grid of positions is stretched?</summary>

The vector of the extra token in front. It belongs to no place in the picture.

</details>
