---
name: research-zeiler-unpool
title: Remember where the largest value was (unpooling)
tags: [deep-learning, computer-vision, pooling, interpretability]
difficulty: Intermediate
---

## Statement

What does a filter deep inside of a network react to? In 2013, Zeiler and Fergus answered this with pictures. They took one strong value and sent it back through the network, layer by layer, down to the pixels. One layer stood in the way: [max pooling](vision-pool-max) throws away three of four values. It cannot be undone, but one can write down where each maximum came from. These notes are called *switches*.

`x` is one map, $(H, W)$. The windows are `size` by `size` and lie side by side, and `size` divides $H$ and $W$. Write two functions:

- `max_pool(x, size)` returns the pair of the largest value of each window and its switch. Both have the shape $(H / \text{size},\, W / \text{size})$. The switch is the place within the window, counted row by row from 0. Among equal values, the first one counts.
- `unpool(pooled, switches, size)` returns a map $(H, W)$. Each value goes to the place in its window that the switch names. All other places are 0.

### Example

```python
x = np.array([[0, 1, 2, 0], [7, 2, 0, 3], [1, 0, 4, 9], [5, 6, 8, 4]])
pooled, switches = max_pool(x, 2)
print(pooled, switches, sep="\n")
print(unpool(pooled, switches, 2))
```

```text output
[[7 3]
 [6 9]]
[[2 3]
 [3 1]]
[[0 0 0 0]
 [7 0 0 3]
 [0 0 0 9]
 [0 6 0 0]]
```

### Rules

- The switches are whole numbers from 0 to $\text{size}^2 - 1$.
- `unpool` works for any values, not only for those that came from `max_pool`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a row for each window</summary>

Reshape to $(H/s,\, s,\, W/s,\, s)$ and swap the two axes in the middle. Then the last two axes are the window, and can be made into one axis of $s^2$ values.

</details>

<details>
<summary>Hint 2: from the switch to the pixel</summary>

Switch $n$ is row `n // size` and column `n % size` of the window. The window $(i, j)$ begins at row `i * size` and column `j * size`.

</details>

## Explanation

The values are back where they were, with zeros around them. Compare this with making a map larger by repeating pixels: then each value would fill its whole window, and the exact places would be lost. For edges and textures, these places are what matters.

The way back through the other layers of a network is not exact either. The filters are applied in their [transposed form](vision-modern-transposed-conv), and a ReLU keeps only what is positive. The result is a picture that shows which pixels, in which arrangement, made this one filter answer. With it, the authors saw that the first layers react to edges and colors, later ones to textures, and the last ones to parts of objects such as faces of dogs and wheels. They also saw that the filters of the best network of that time skipped fine patterns because its first step was too large. They made the step smaller and won the competition of that year.

You have written something else on the way. In training, the gradient of max pooling goes to the largest value of each window, and all others get 0. This is `unpool(gradient, switches, size)`. The switches come from the way there, and the values are now the gradients.

The same idea is used in networks that label every pixel: they store the switches on the way down, and unpool with them on the way up.

## Afterwards

<details>
<summary>What is a switch?</summary>

The place of the largest value within its window. It is noted while pooling, so that the value can later be put back there.

</details>

<details>
<summary>What is lost in max pooling, even with the switches?</summary>

All values that were not the largest. Unpooling puts zeros in their place.

</details>

<details>
<summary>What does unpooling have to do with the gradient of max pooling?</summary>

It is the same operation. Only the largest pixel of each window has influenced the result, so it gets the whole gradient, and the others get 0.

</details>
