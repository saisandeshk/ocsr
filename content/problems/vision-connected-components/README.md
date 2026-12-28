---
name: vision-connected-components
title: How many things are there, and how large are they? (connected components)
tags: [computer-vision, image-processing, segmentation]
difficulty: Intermediate
---

## Statement

A mask says which pixels belong to cells. It does not say which pixels belong to *the same* cell, so it cannot answer how many cells there are or how large each one is. Pixels that touch each other form one thing, a *connected component*. First every thing gets a number, and then the numbers are used to measure all things at once.

A mask is $(H, W)$ with 0 and 1. Write two functions:

- `label_components(mask, neighbors=4)` returns the pair `(labels, count)`. `labels` is $(H, W)$ of whole numbers: 0 for the background and $1, \dots, \text{count}$ for the things. With `neighbors=4`, pixels touch if they share a side. With `neighbors=8`, a common corner is enough. The things are numbered in the order in which their first pixels appear if one reads the picture row by row.
- `measure(labels, count)` returns the triple `(areas, centers, boxes)`. Row $i$ belongs to the thing with the number $i + 1$.
  - `areas`, $(\text{count},)$: the number of pixels.
  - `centers`, $(\text{count}, 2)$: the mean row and the mean column.
  - `boxes`, $(\text{count}, 4)$: the first row, the first column, the last row and the last column that it reaches.

### Example

```python
rows = ["##......", "##..#...", "...#..##", "......##", ".##.....", ".####..."]
mask = np.array([[int(c == "#") for c in row] for row in rows])
labels, count = label_components(mask)
print(labels)
areas, centers, boxes = measure(labels, count)
for i in range(count):
    print(f"{i + 1}: area {areas[i]}, center {centers[i].round(2)}, box {boxes[i]}")
print("with corners:", label_components(mask, neighbors=8)[1])
```

```text output
[[1 1 0 0 0 0 0 0]
 [1 1 0 0 2 0 0 0]
 [0 0 0 3 0 0 4 4]
 [0 0 0 0 0 0 4 4]
 [0 5 5 0 0 0 0 0]
 [0 5 5 5 5 0 0 0]]
1: area 4, center [0.5 0.5], box [0 0 1 1]
2: area 1, center [1. 4.], box [1 4 1 4]
3: area 1, center [2. 3.], box [2 3 2 3]
4: area 4, center [2.5 6.5], box [2 6 3 7]
5: area 6, center [4.67 2.17], box [4 1 5 4]
with corners: 4
```

### Rules

- A mask with nothing in it gives a count of 0 and arrays with no rows.
- One thing can have 100,000 pixels and be as winding as a snake.
- `mask` and `labels` are not changed.

### Hints

<details>
<summary>Hint 1: from one pixel to the whole thing</summary>

Go through the picture. At a 1 without a number, begin a new thing: give the pixel the number and put it on a list. As long as the list is not empty, take a pixel from it, and give the number to all its neighbors that are 1 and have none yet, and put them on the list. A function that calls itself for each pixel goes too deep.

</details>

<details>
<summary>Hint 2: measuring without a loop over the pixels</summary>

`np.bincount(labels.ravel())` counts all numbers at once, and `np.bincount(labels.ravel(), weights=rows.ravel())` adds up the rows of the pixels for each number. Leave out entry 0, which is the background.

</details>

<details>
<summary>Hint 3: boxes</summary>

Start with a very large first row for each thing. `np.minimum.at(first, number, row)` then takes the minimum for many pixels at once, even if a number occurs many times.

</details>

## Theory

### Each pixel is taken once

A pixel gets its number at the moment when it is put on the list, not when it is taken from it. So it is on the list at most once. Each pixel on the list looks at 4 or 8 neighbors. The whole work therefore grows with the number of pixels, whatever forms the things have.

If one gives the number only when a pixel is taken from the list, the result is the same. But a pixel can be put on the list by each of its neighbors, and the list grows several times as long.

## Explanation

With the labels at hand, a picture has become a table: one row for each cell, with area, center and box. Now one can sort out what is too small, count, or follow a cell from one picture to the next. Before this step, one usually [cleans the mask](vision-morphological-operations), since every speck would count as a thing.

Four or eight neighbors? In the example, two pixels that touch at a corner are two things or one. If a ring is closed only by corners, then with 8 neighbors it is one thing, and the inside should be separate from the outside. For this, the background must be counted with 4 neighbors. The two choices belong together: 8 for the one and 4 for the other.

Two cells that touch are one component, however clearly the eye sees two. Then one needs more than the mask. A common way is to look for the points deep inside, far from the border, and to let the things grow from there.

Ready functions are `scipy.ndimage.label` and `cv2.connectedComponentsWithStats`. They are faster but give the same table.

## Afterwards

<details>
<summary>Why must a pixel get its number when it is put on the list?</summary>

Otherwise several neighbors can put it on the list before it is taken, and the work is done many times.

</details>

<details>
<summary>Can the center of a thing lie outside of it?</summary>

Yes. In a ring or a crescent, the mean place of the pixels lies in the empty middle.

</details>

<details>
<summary>What happens to two cells that touch each other in the mask?</summary>

They get one number and count as one. The mask does not contain the border between them.

</details>
