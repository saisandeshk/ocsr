---
name: research-yolo-decode-xy
title: The cell in which the middle lies (YOLO)
tags: [computer-vision, object-detection]
difficulty: Intermediate
---

## Statement

Older detectors looked at an image thousands of times, once for each place where something might be. YOLO looks once. It lays a grid of $S \times S$ cells over the image, and each cell answers for the object whose *center* lies in it. The output of the network is one array, $(S, S, 5 + C)$ for $C$ classes. For each cell it holds

| numbers | meaning |
| --- | --- |
| `0`, `1` | $x$ and $y$ of the center inside the cell, from 0 (left, top) to 1 |
| `2`, `3` | width and height, as a share of the whole image |
| `4` | confidence: is there an object? |
| `5` … | one probability for each class |

The image is a square of `size` pixels. Write both directions.

- `to_grid(boxes, classes, S, C, size)` makes the array that the network should give for the right boxes, $(K, 4)$ as $(x_1, y_1, x_2, y_2)$ in pixels, and their classes, $(K,)$. The cell of each object gets its four numbers, a confidence of 1, and a 1 at its class. All else is 0. The first axis is the row of the cell, the second the column.
- `from_grid(grid, size, least=0.25)` reads such an array. The score of a cell is its confidence times its largest class probability. Return a triple for all cells with a score of at least `least`: the boxes, $(K, 4)$ in pixels, their classes, $(K,)$, and their scores, $(K,)$. The cells come row by row.

### Example

Three objects in an image of 90 pixels with 3 by 3 cells of 30 pixels. The centers are (45, 45), (75, 15) and (50, 40). Only two come back.

```python
boxes = np.array([[30, 25, 60, 65], [66, 6, 84, 24], [45, 35, 55, 45]])
grid = to_grid(boxes, np.array([0, 1, 1]), S=3, C=2, size=90)
print(grid[1, 1].round(3))
for part in from_grid(grid, size=90):
    print(part.round(3).tolist())
```

```text output
[0.667 0.333 0.111 0.111 1.    0.    1.   ]
[[66.0, 6.0, 84.0, 24.0], [45.0, 35.0, 55.0, 45.0]]
[1, 1]
[1.0, 1.0]
```

The first and the third object have their centers in the same cell, and a cell has room for one.

### Rules

- If several objects fall into one cell, the last one in the list stays.
- A center on the right or lower edge of the image belongs to the last cell.
- If two classes of a cell have the same probability, the lower class counts.
- Without objects, the grid is all zeros. If no cell reaches `least`, the shapes are $(0, 4)$, $(0,)$ and $(0,)$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which cell?</summary>

Measure the center in cells instead of pixels: 45 pixels are 1.5 cells of 30. What do the whole part and the rest of this number say?

</details>

<details>
<summary>Hint 2: row and column</summary>

The array has the row first, and the row comes from $y$. A box has $x$ first.

</details>

<details>
<summary>Hint 3: reading only some cells</summary>

`np.nonzero(scores >= least)` returns the rows and the columns of all cells that count, row by row. With both you can pick them out of the array at once: `grid[rows, columns]` has the shape $(K, 5 + C)$.

</details>

## Theory

### Why the center, and what is it for?

Each object belongs to exactly one cell, however large it is. So there are fewer double boxes to clean up afterwards, and the network can be trained with one plain formula: the squared distance between its output and the array from `to_grid`. For the cells without an object, only the confidence is compared.

### What the grid costs

The first YOLO had 7 by 7 cells, and each could report two boxes of one class. If a flock of a hundred birds lies in ten cells, at most twenty are found. Later versions have finer grids, several shapes for each cell, and three resolutions at once.

## Explanation

The numbers are chosen so that all of them lie between 0 and 1. The center is measured in the cell, because the cell knows only its own surroundings. The width is measured by the image, because an object can be larger than its cell.

The score multiplies two answers: is there anything, and if so, what is it? A cell that is sure about "dog" and unsure whether anything is there at all gets a low score. In the paper, the confidence also learns how well the box will lie: its target is the [IoU](vision-box-iou) between the box that the network gives and the right one, instead of 1. And the loss compares the square roots of width and height, so that 5 pixels too many count more for a small box than for a large one.

In later versions, the network gives any numbers, and a sigmoid pushes the center into its cell: $x = (\text{column} + \sigma(t_x)) \cdot \text{cell}$. Width and height become [factors for an anchor](vision-box-encode-decode).

`from_grid` is what runs on each frame of a video. It has no loop, and [non-maximum suppression](vision-non-maximum-suppression) follows, because neighboring cells may both feel responsible for a center near their border.

## Afterwards

<details>
<summary>In YOLO, which cell answers for an object that covers half of the image?</summary>

The one in which its center lies, and no other.

</details>

<details>
<summary>Why did the first YOLO miss birds in a flock?</summary>

Each cell reports one kind of object at a time and only few boxes. Many centers fall into the same cell, and all but one or two are lost.

</details>

<details>
<summary>What are the two factors of a cell's score?</summary>

The confidence that there is an object at all, and the probability of the class if there is one.

</details>
