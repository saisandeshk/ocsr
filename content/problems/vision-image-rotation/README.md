---
name: vision-image-rotation
title: Ask every new pixel where it came from (image rotation)
tags: [computer-vision, image-processing, geometry]
difficulty: Intermediate
---

## Statement

To turn a picture, one computes for each pixel where it goes and puts it there. This sounds right, and the result is full of holes. The way that works goes backwards: walk over the *new* picture and ask each place where it was in the old one. You write both and count the holes.

A picture `img` is $(H, W)$, and it turns around its middle, the row $c_y = (H - 1)/2$ and the column $c_x = (W - 1)/2$. An angle $\alpha$ is in degrees, counterclockwise as one sees it on the page. Rows are counted *downwards*. So a pixel that is $d_y$ rows below and $d_x$ columns to the right of the middle lands at

$$d_y' = \cos\alpha \cdot d_y - \sin\alpha \cdot d_x, \qquad d_x' = \sin\alpha \cdot d_y + \cos\alpha \cdot d_x$$

Write two functions, both returning a picture of the same shape and type:

- `rotate_forward(img, angle_deg)` puts every pixel of `img` to the place where it lands, rounded to the nearest row and column. Pixels that land outside are dropped. Places on which nothing lands stay 0.
- `rotate_nearest(img, angle_deg)` asks for every place of the new picture where it was before the turn, rounds this to the nearest pixel, and takes its value. If it was outside, the value is 0.

### Example

A square of 5 by 5 pixels, turned by 25 degrees in both ways. Then the holes in a large picture.

```python
img = np.zeros((11, 11), dtype=int)
img[3:8, 3:8] = 1
pushed, pulled = rotate_forward(img, 25), rotate_nearest(img, 25)
for a, b in zip(pushed, pulled):
    print("".join(".#"[v] for v in a), "  ", "".join(".#"[v] for v in b))
middle = np.s_[100:300, 100:300]
for angle in (10, 45):
    full = rotate_forward(np.ones((400, 400)), angle)
    print(f"{angle} degrees: {1 - full[middle].mean():.1%} of the places are holes")
```

```text output
...........    ...........
...........    ...........
......#....    ......#....
....###....    ....###....
..##.#.#...    ..######...
...#####...    ...#####...
...#.#.##..    ...######..
....###....    ....###....
....#......    ....#......
...........    ...........
...........    ...........
10 degrees: 2.6% of the places are holes
45 degrees: 17.1% of the places are holes
```

### Rules

- Round with `np.rint`. The tests have no place exactly in the middle between two pixels.
- In `rotate_forward`, two pixels can land on the same place. Either of them may win.
- `img` is not changed.

### Hints

<details>
<summary>Hint 1: the way back</summary>

The turn is undone by the turn with $-\alpha$. So both functions can use the same helper, which computes where all places land for an angle.

</details>

<details>
<summary>Hint 2: all places at once</summary>

`y, x = np.indices(img.shape)` are the rows and the columns of all pixels, each $(H, W)$. Then a mask `inside` says which computed places are in the picture. `out[inside] = img[y_old[inside], x_old[inside]]` fills the new picture.

</details>

## Theory

### Where the formula comes from

In mathematics, $x$ goes to the right, $y$ goes *up*, and a turn by $\alpha$ sends $(x, y)$ to $(\cos\alpha\, x - \sin\alpha\, y,\; \sin\alpha\, x + \cos\alpha\, y)$. In a picture, $d_x = x$ and $d_y = -y$. Put this in:

$$d_x' = \cos\alpha\, d_x + \sin\alpha\, d_y, \qquad d_y' = -(\sin\alpha\, d_x - \cos\alpha\, d_y) = \cos\alpha\, d_y - \sin\alpha\, d_x$$

A check with 90 degrees: the pixel to the right of the middle, $d_y = 0$ and $d_x = 1$, lands at $d_y' = -1$, one row *above* the middle. That is counterclockwise. If you forget that rows count downwards, everything turns the wrong way.

### Why there are holes

A turn does not change areas, so on average there is one landing pixel for each place. But only on average. Turned by 45 degrees, the rows of pixels lie across the grid of the new picture. Some places are hit twice, and as many are missed. The question "where does this pixel go?" has one answer for each old pixel, but nothing makes sure that every new place gets one. The question "where was this place?" has exactly one answer for each new place, so there cannot be a hole.

## Explanation

The same is true for every change of form: bending, zooming, correcting a lens, laying a photo on a wall in perspective. One needs the way *back*, from the new picture to the old one. Libraries therefore often ask for the inverse of what you have in mind. If a picture turns the wrong way or shrinks in place of growing, that is the first thing to check.

`rotate_nearest` takes the nearest pixel. This is right for masks and class numbers, where a mean between "cat" and "tree" makes no sense. For photos, straight lines get small steps, and one takes a [mixture of four pixels](vision-bilinear-resize) at the computed place. The way of going back is the same.

The corners of the picture turn out of the frame and are lost. To keep them, the new picture has to be larger, for example $H |\cos\alpha| + W |\sin\alpha|$ rows. And each turn with rounding loses a little. So turn the original once by the full angle, not ten times by a tenth of it.

## Afterwards

<details>
<summary>Why does one go from the new picture back to the old one?</summary>

Each new place then gets exactly one value. In the other direction, some places get two values and others none.

</details>

<details>
<summary>A mask with class numbers is turned together with its photo. Which way of reading the values does each need?</summary>

The mask needs the nearest pixel, because class numbers cannot be mixed. The photo looks better with a mixture of the four nearest pixels.

</details>

<details>
<summary>Why is there a minus in front of the sine in the formula for the rows?</summary>

Rows are counted downwards. A counterclockwise turn moves a pixel on the right side up, to a smaller row.

</details>
