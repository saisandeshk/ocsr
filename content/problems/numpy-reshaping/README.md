---
name: numpy-reshaping
title: Cut an image into tiles
tags: [numpy, reshape, transpose, vision]
difficulty: Intermediate
---

## Statement

A vision transformer does not read pixels. It cuts the image into square tiles, 16 by 16 pixels each, and reads one tile after the other, like the words of a sentence. In NumPy, this takes two reshapes and a transpose. Leave out the transpose, and the shapes are right and the tiles are scrambled.

Write two functions, without a loop.

`to_tiles(image, size)` takes an image $(H, W, C)$ whose height and width are multiples of `size`. It returns the tiles as an array $(T, \text{size}, \text{size}, C)$, row by row from the upper left to the lower right.

`from_tiles(tiles, height, width)` puts them together again and returns the image $(H, W, C)$.

```text
 0  1 |  2  3
 4  5 |  6  7          tile 0:  0  1       tile 1:  2  3
------+------                   4  5                6  7
 8  9 | 10 11
12 13 | 14 15          tile 2:  8  9       tile 3:  10 11
                               12 13                14 15
```

### Example

```python
image = np.arange(16).reshape(4, 4, 1)
tiles = to_tiles(image, 2)
print(tiles.shape)
print(tiles[1, :, :, 0])
print(np.array_equal(from_tiles(tiles, 4, 4), image))
```

```text output
(4, 2, 2, 1)
[[2 3]
 [6 7]]
True
```

### Rules

- If the size does not fit into the height or the width, raise a `ValueError`.
- The image need not be square.

### Hints

<details>
<summary>Hint 1: more axes first</summary>

Along the height, a pixel has two addresses: in which row of tiles it lies, and in which row inside of the tile. Split the axis $H$ into $(H / s, s)$, and the axis $W$ in the same way. This is a reshape that moves nothing. Which shape do you have now?

</details>

<details>
<summary>Hint 2: what belongs together must stand together</summary>

To make one axis out of two, they have to be neighbors. The number of the tile consists of the first and the third axis. Bring them side by side.

</details>

<details>
<summary>Hint 3: the way back</summary>

The same steps in the opposite order. Swapping two axes twice gives the old order again.

</details>

## Theory

### What reshape does, and what not

`reshape` reads the numbers in their order, the last axis fastest, and writes the new shape around them. It never changes the order. For `image.reshape(-1, 2, 2, 1)`, tile 0 would be 0, 1, 2, 3: the first four numbers of the line. This is a stretch of the first row and no tile.

A tile is made of pieces that are far apart in the line. To bring them together, the *order* has to change, and only `transpose` does this. So the recipe for all such tasks is: split the axes with a reshape, sort them with a transpose, and join them with a second reshape.

### Which of the steps copies?

Splitting an axis is always a view. Transposing as well. Joining is a view only if the two axes lie one behind the other in memory, and after the transpose they do not. So the second reshape makes a copy, silently. In PyTorch, `view` would refuse there and `reshape` copies.

## Explanation

After the first reshape, the axes are (row of tiles, row inside, column of tiles, column inside, color). The transpose `(0, 2, 1, 3, 4)` brings the two numbers of the tile to the front.

For the way back, the same permutation is right, because it only swaps two axes. In general one needs the inverse, `np.argsort(axes)`.

`einops` writes this in one line that says what it means: `rearrange(image, "(r h) (c w) k -> (r c) h w k", h=2, w=2)`. It is worth a look as soon as you have more than two such steps in a program.

Models often scale the image to 224 by 224 first. With tiles of 16 this gives 14 by 14, a sentence of 196 words.

## Afterwards

<details>
<summary>What is the recipe for cutting an array into blocks?</summary>

Split each axis into two with a reshape, bring the axes that belong together side by side with a transpose, and join them with a second reshape.

</details>

<details>
<summary>What is the difference between `a.reshape(3, 2)` and `a.T` for an array of the shape (2, 3)?</summary>

The reshape keeps the numbers in their order and only draws the lines elsewhere. The transpose turns rows into columns, which is another order.

</details>
