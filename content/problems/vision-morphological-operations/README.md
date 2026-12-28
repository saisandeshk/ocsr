---
name: vision-morphological-operations
title: Clean a mask without moving its shapes (erosion, dilation, opening, closing)
tags: [computer-vision, image-processing, segmentation]
difficulty: Intermediate
---

## Statement

A program has marked in a photo what belongs to a cell and what does not. The mask is almost right: there are specks where nothing is, and small holes within the cells. Two operations with a small square window clean it up. One shrinks all shapes, the other grows them. In the right order, they remove the small things and give the large ones their old size back.

A mask is $(H, W)$ with the values 0 and 1, and `k` is the side of the window, an odd number. The window lies with its center on a pixel. Write four functions, all returning a mask $(H, W)$:

- `erode(mask, k)` is 1 where the whole window is 1.
- `dilate(mask, k)` is 1 where at least one pixel in the window is 1.
- `opening(mask, k)` erodes and then dilates. This removes specks.
- `closing(mask, k)` dilates and then erodes. This fills holes.

Outside of the picture, everything is 0.

### Example

A shape with a hole, a thin arm, and two specks.

```python
rows = ["#...........", "....######..", "....######..", "....##.####.",
        "....######..", "....######..", ".#.........."]
mask = np.array([[int(c == "#") for c in row] for row in rows])
shown = [mask, opening(mask, 3), closing(mask, 3), opening(closing(mask, 3), 3)]
print("mask           opening        closing        closing, then opening")
for lines in zip(*shown):
    print("   ".join("".join(".#"[v] for v in line) for line in lines))
```

```text output
mask           opening        closing        closing, then opening
#...........   ............   #...........   ............
....######..   .......###..   ....######..   ....######..
....######..   .......###..   ....######..   ....######..
....##.####.   .......###..   ....#######.   ....######..
....######..   .......###..   ....######..   ....######..
....######..   .......###..   ....######..   ....######..
.#..........   ............   .#..........   ............
```

### Rules

- The closing never removes a pixel, not even at the border of the picture. So `closing` is `dilate` and `erode` on a mask with a frame of $(k - 1)/2$ zeros on all sides, and the frame is cut off at the end.
- The result has the same type as `mask`, which is not changed. Tests use whole numbers.
- `k` can be 1, and it can be larger than the picture.

### Hints

<details>
<summary>Hint 1: all windows at once</summary>

Pad the mask with $(k-1)/2$ zeros. `np.lib.stride_tricks.sliding_window_view(padded, (k, k))` then has the shape $(H, W, k, k)$, one window for each pixel. No numbers are copied for this.

</details>

<details>
<summary>Hint 2: "all" and "at least one"</summary>

For zeros and ones, "all are 1" is the minimum of the window, and "at least one is 1" is the maximum.

</details>

<details>
<summary>Hint 3: why the closing needs a frame</summary>

A shape at the border grows beyond it, and what is outside gets lost. The erosion then finds zeros there and eats into the shape. With a frame, there is room for what grows.

</details>

## Theory

### What the opening keeps

A pixel survives the erosion if it is the center of a $k$ by $k$ square that lies completely within the shape. The dilation then paints the full square around each such center. So the opening is the union of all $k$ by $k$ squares that fit into the shape. This says at once what happens:

- A speck or a line thinner than $k$ has no room for the square, and it vanishes.
- A rectangle with sides of at least $k$ stays exactly as it is, with its corners.
- Nothing is ever added.
- A second opening changes nothing. The union of the squares contains the same squares.

### Two operations, one idea

The window is all 1 exactly if there is no 0 in it. So eroding the shape is the same as dilating the background, apart from the border of the picture. In the same way, the closing is the opening of the background: it fills every place in which no square of zeros has room.

## Explanation

In the example, the opening removes the specks and the arm. But it also takes away the left part of the shape. Between the hole and the border, only two columns are left there, and no square of 3 by 3 fits in. The closing fills the hole and keeps the specks. One after the other, both faults are gone. The order matters. If the holes are frequent, close first, as here. If the specks are dense, the closing may join them to a lump, so open first.

The size of the window says what counts as small. That is the strength of the method and its limit: it knows nothing about cells. A real thing that is smaller than the window is removed as well, and two cells with a narrow gap between them grow together. Look at both kinds of mistakes before you choose `k`.

After cleaning, one often counts the [separate shapes](vision-connected-components). The difference between dilation and erosion is of use too. It is a thin band along each border.

The erosion takes the minimum of a window and the dilation the maximum, so the dilation is [max pooling](vision-pool-max) with a stride of 1. And both work without change on gray pictures.

## Afterwards

<details>
<summary>Which operation removes specks, and which one fills holes?</summary>

The opening, erosion first, removes specks. The closing, dilation first, fills holes.

</details>

<details>
<summary>Why does a large rectangle keep its size after an opening, but a disc does not keep its form exactly?</summary>

The opening is the union of all squares that fit in. They fill a rectangle completely. In the round border of a disc, some pixels are reached by no square.

</details>

<details>
<summary>What does a second opening with the same window do?</summary>

Nothing. All squares that fit into the shape are still there.

</details>
