---
name: vision-cnn-flatten
title: Flatten, and find the way back
tags: [deep-learning, computer-vision, cnn]
difficulty: Beginner
---

## Statement

A convolutional network works on maps with a height and a width, and its last layer wants a plain row of features. Flattening puts one into the other. No number changes, but from here on each weight of the last layer belongs to one channel, one row and one column. When you want to see what a weight looks at, you have to know which.

**There.** `flatten(x, start_dim=0)` joins all axes from `start_dim` on into a single one, and leaves those before it alone.

| `x` | `start_dim` | result |
| --- | --- | --- |
| `(C, H, W)`, one image | 0 | `(C*H*W,)` |
| `(N, C, H, W)`, a batch | 1 | `(N, C*H*W)` |

The last axis runs fastest: first come the columns of a row, then the next row, then the next channel.

**And back.** `pixel_of(index, shape)` takes a position in the flat row and the shape `(C, H, W)`, and returns the tuple `(channel, row, column)` it came from.

### Example

Two channels of 2 by 3, filled with the numbers from 0 to 11. So each number is its own position in the flat row.

```python
image = np.arange(12).reshape(2, 2, 3)
print(image[1])
print(flatten(image))
print(pixel_of(10, image.shape))
print(flatten(np.stack([image, image + 100]), start_dim=1).shape)
```

```text output
[[ 6  7  8]
 [ 9 10 11]]
[ 0  1  2  3  4  5  6  7  8  9 10 11]
(1, 1, 1)
(2, 12)
```

### Rules

- A batch may be empty: `(0, 3, 4, 4)` with `start_dim=1` becomes `(0, 48)`.
- `pixel_of` is whole-number arithmetic. Leave out `np.unravel_index`, which does all of it.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: which lengths stay</summary>

A shape is a tuple, and can be cut: `x.shape[:start_dim]` are the axes that stay. How long is the new one?

</details>

<details>
<summary>Hint 2: an empty batch</summary>

`reshape(0, -1)` fails, because 0 numbers fit any length and NumPy cannot guess which you mean. Work out the length yourself. `math.prod` multiplies the numbers of a tuple.

</details>

<details>
<summary>Hint 3: from the outside in</summary>

A channel has `H * W` numbers. How many full channels lie before `index`, and how many numbers are left over? Then do the same with the rows.

</details>

## Theory

### Where a number ends up

Before channel $c$ lie $c$ full channels of $H \cdot W$ numbers. Within the channel, $r$ full rows of $W$ numbers lie before row $r$. So

$$\text{index} = (c \cdot H + r) \cdot W + \text{column}$$

Division by $W$ with a remainder undoes the last step: the remainder is the column, and the quotient is $c \cdot H + r$. Dividing that by $H$ gives the row and the channel.

## Explanation

`reshape` moves nothing. The numbers lie in memory in this order already, and only the description of the shape changes.

The order is a convention between the network and its weights. If the images come as `(H, W, C)`, as many libraries store them, flattening gives a row of the same length in another order. A last layer that was trained on the other one then gets every feature in the wrong place, and no error is raised.

`torch.flatten(x, 1)` is the usual line in PyTorch, and `torch.nn.Flatten()` starts at axis 1 by itself. Writing `x.view(-1)` for a batch is the mistake to look out for: it joins the images as well.

## Afterwards

<details>
<summary>A batch of features has the shape `(32, 64, 7, 7)`. What shape does the last layer get, and how many inputs does it have?</summary>

`(32, 3136)`. It has $64 \cdot 7 \cdot 7 = 3136$ inputs. The batch axis stays.

</details>

<details>
<summary>At which position does the number of channel 2, row 0, column 3 stand, for a shape `(4, 5, 6)`?</summary>

$(2 \cdot 5 + 0) \cdot 6 + 3 = 63$.

</details>
