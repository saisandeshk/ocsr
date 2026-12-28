---
name: vision-pool-max
title: Keep the loudest
tags: [deep-learning, computer-vision, pooling]
difficulty: Beginner
---

## Statement

A map says for each place how strongly a filter has answered there. For the next layer it is often enough to know that there *was* an edge somewhere in a small area, not at exactly which pixel. *Max pooling* divides the map into windows and keeps the largest value of each.

Write `max_pool2d(image, kernel_size, stride=None)`. `image` has the shape $(C, H, W)$. Each window is `kernel_size` high and wide, and the next one begins `stride` places further. Without a `stride`, the windows lie side by side: the step is as large as the window. The result has the shape $(C, H', W')$ with

$$H' = \left\lfloor \frac{H - k}{s} \right\rfloor + 1, \qquad W' = \left\lfloor \frac{W - k}{s} \right\rfloor + 1$$

### Example

```python
image = np.array([[[1, 5, 2, 0], [3, 4, 1, 1], [0, 0, 7, 8], [0, 2, 6, 9]]])
print(max_pool2d(image, 2))
print(max_pool2d(image, 2, stride=1))
```

```text output
[[[5 2]
  [2 9]]]
[[[5 5 2]
  [4 7 8]
  [2 7 9]]]
```

### Rules

- Each of the $C$ maps is by itself. Nothing is mixed between them.
- What is left over at the right and at the bottom is not used.
- All values can be below 0. The result has the type of the image.
- `image` is not changed.

### Hints

<details>
<summary>Hint 1: all maps at once</summary>

`image[:, top : top + k, left : left + k]` is the window at one place for all maps, $(C, k, k)$. Along which axes do you take the maximum, so that one number is left for each map?

</details>

<details>
<summary>Hint 2: which step, if none is given?</summary>

`stride or kernel_size` looks handy. It also replaces a 0, which would hide a mistake of the caller. What does one ask for instead?

</details>

## Theory

### Small moves disappear

If an edge moves by one pixel and stays inside of its window, the result is the same. This is *invariance*: a cat is a cat, whether it sits a little further to the left or not. The price is that the exact place is lost. For the question "is there a cat?" that does not matter. For "outline the cat" it does, and networks for this task bring the places back later.

### Why the largest and not the mean

The map answers "how sure am I that there is an edge here?" If one of four places is sure, the area has an edge. The mean would water this down: one strong answer and three zeros give a quarter. At the very end of a network it is the other way round: there one mostly takes the mean over the whole map, *global average pooling*, since every place should have a say.

### The gradient

On the way back, all of the gradient goes to the place that had the largest value, and nothing to the others. Only the winner learns.

## Explanation

Pooling has no weights. It halves the height and the width, so that the next layers have a quarter of the work, and it makes what they see larger, like a convolution with [larger steps](vision-conv-stride). Many newer networks use such convolutions instead, because these can learn what to keep.

Beginning with an array of zeros and taking the maximum of it and the window would be wrong for maps with values below 0. Behind a ReLU nobody would notice, and without one it is a mistake that is hard to find.

Without a loop: `sliding_window_view(image, (k, k), axis=(1, 2))[:, ::s, ::s].max(axis=(3, 4))`.

## Afterwards

<details>
<summary>What does max pooling with a window of 2 and steps of 2 do to a map of 32 by 32?</summary>

It keeps the largest value of each 2 by 2 tile and makes it 16 by 16. There are no weights in it.

</details>

<details>
<summary>What does a network gain and lose by pooling?</summary>

Small moves of the input change nothing any more, and there is less to compute. The exact places are lost.

</details>

<details>
<summary>Where does the gradient go in max pooling?</summary>

All of it to the place with the largest value in each window. The others get 0.

</details>
