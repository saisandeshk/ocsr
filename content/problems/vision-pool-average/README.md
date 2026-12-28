---
name: vision-pool-average
title: Every pixel gets the same share (average pooling)
tags: [deep-learning, computer-vision, pooling, backpropagation]
difficulty: Beginner
---

## Statement

A map of features is made smaller by looking at one window after the other. [Max pooling](vision-pool-max) keeps the largest value of each and answers "was it anywhere here?". *Average pooling* takes the mean and answers "how much of it was here?". Networks need the way back as well: how do the pixels share the gradient?

Let $k$ be `kernel_size` and $s$ the stride, by default $s = k$. `image` is $(C, H, W)$. Write two functions:

- `avg_pool2d(image, kernel_size, stride=None)` returns the mean of each window, $(C, H', W')$. The window at $(i, j)$ begins at row $i s$ and column $j s$, and

$$H' = \left\lfloor \frac{H - k}{s} \right\rfloor + 1, \qquad W' = \left\lfloor \frac{W - k}{s} \right\rfloor + 1$$

- `avg_pool2d_backward(grad_output, shape, kernel_size, stride=None)` goes back. `grad_output`, $(C, H', W')$, is the gradient of the loss with respect to the result, and `shape` is $(C, H, W)$. Return the gradient with respect to the image, $(C, H, W)$.

### Example

A fine checkerboard is made half as large, once by leaving out every second pixel, and once with the mean. Then the way back for a larger window that moves by one step at a time.

```python
board = (np.indices((4, 4)).sum(axis=0) % 2)[None].astype(float)
print(board[0])
print("every second pixel:", board[0, ::2, ::2].tolist())
print("mean of each window:", avg_pool2d(board, 2)[0].tolist())
print(avg_pool2d_backward(np.ones((1, 2, 2)), (1, 4, 4), 3, stride=1)[0] * 9)
```

```text output
[[0. 1. 0. 1.]
 [1. 0. 1. 0.]
 [0. 1. 0. 1.]
 [1. 0. 1. 0.]]
every second pixel: [[0.0, 0.0], [0.0, 0.0]]
mean of each window: [[0.5, 0.5], [0.5, 0.5]]
[[1. 2. 2. 1.]
 [2. 4. 4. 2.]
 [2. 4. 4. 2.]
 [1. 2. 2. 1.]]
```

### Rules

- Each of the $C$ maps is by itself.
- What is left over at the right and at the bottom is not used, and its gradient is 0.
- The results hold floats, even if the image holds whole numbers.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: what one pixel does to one mean</summary>

A mean of $k^2$ pixels changes by $1/k^2$ if one of them changes by 1. So each pixel of a window gets $1/k^2$ of the gradient of this window.

</details>

<details>
<summary>Hint 2: windows that overlap</summary>

If the stride is smaller than the window, a pixel is part of several means. Then its gradient is the sum of what it gets from each. Start with zeros and add.

</details>

## Explanation

Leaving out pixels is dangerous. The checkerboard turned into a black square, since every second pixel happens to be black. A pattern that is finer than the new grid does not vanish, it turns into something wrong. This is called *aliasing*. The mean of each window gives an even gray, which is what one sees from far away. So averaging before one makes a picture smaller is more than a detail, and many networks lost some of their stability against small shifts because they left it out.

The way back is different from that of max pooling. There, only the largest pixel of each window learns, and all others get nothing. Here everybody gets the same small share, whether they mattered or not. Both can be useful. For sharp evidence such as an edge, the maximum is the better summary. For the question of how much of a picture is grass, it is the mean.

Average pooling is also an ordinary convolution, one filter for each map, whose weights are all $1/k^2$ and never learned. With one window as large as the whole map, it is called global average pooling, and most networks for pictures [end with it](vision-network-in-network).

## Afterwards

<details>
<summary>What is the difference between the gradients of average and max pooling?</summary>

In average pooling, each of the $k^2$ pixels of a window gets $1/k^2$ of its gradient. In max pooling, the largest one gets all of it, and the others get 0.

</details>

<details>
<summary>What can go wrong if a picture is made smaller by leaving out pixels?</summary>

Patterns that are finer than the new grid turn into other patterns that are not there. A fine checkerboard can become black. Averaging first avoids it.

</details>

<details>
<summary>Which convolution does the same as average pooling?</summary>

One with a filter for each map, with all weights equal to $1/k^2$, and the same stride.

</details>
