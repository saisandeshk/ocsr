---
name: vision-pool-adaptive-average
title: Any size in, one size out (adaptive average pooling)
tags: [deep-learning, computer-vision, pooling]
difficulty: Beginner
---

## Statement

A linear layer wants a fixed number of inputs, while photos come in all sizes. With ordinary pooling one chooses the window, and the size of the result follows from it. *Adaptive* pooling turns this around: one chooses the size of the result, and the windows follow.

Along an axis with $n$ pixels and $m$ results, window $i$ goes from the pixel $a_i$ up to, but not including, $b_i$:

$$a_i = \left\lfloor \frac{i \cdot n}{m} \right\rfloor \qquad b_i = \left\lceil \frac{(i + 1) \cdot n}{m} \right\rceil$$

Write two functions:

- `windows(n, m)` returns the list of the $m$ pairs $(a_i, b_i)$.
- `adaptive_avg_pool2d(image, output_size=(1, 1))` takes an image $(C, H, W)$ and returns the means, $(C, H', W')$, with $(H', W')$ as `output_size`. Rows and columns have windows of their own.

### Example

```python
print("10 to 5:", windows(10, 5))
print("7 to 3: ", windows(7, 3))
print("2 to 5: ", windows(2, 5))
for H, W in ((6, 6), (13, 9), (3, 2)):
    photo = (np.arange(H)[:, None] + 0.5) / H + np.zeros((1, H, W))
    print((H, W), adaptive_avg_pool2d(photo, (3, 2)).round(2).tolist())
```

```text output
10 to 5: [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10)]
7 to 3:  [(0, 3), (2, 5), (4, 7)]
2 to 5:  [(0, 1), (0, 1), (0, 2), (1, 2), (1, 2)]
(6, 6) [[[0.17, 0.17], [0.5, 0.5], [0.83, 0.83]]]
(13, 9) [[[0.19, 0.19], [0.5, 0.5], [0.81, 0.81]]]
(3, 2) [[[0.17, 0.17], [0.5, 0.5], [0.83, 0.83]]]
```

The photos get brighter from top to bottom. Whatever their size is, the result has three rows and two columns, and says nearly the same.

### Rules

- The result can be larger than the image. Then windows repeat pixels.
- Use whole numbers for the borders. $\lceil a / b \rceil$ with floats can be wrong by one.
- The results hold floats. `image` is not changed.

### Hints

<details>
<summary>Hint 1: rounding up without floats</summary>

`-(-a // b)` is $\lceil a / b \rceil$, because `//` rounds down, also for negative numbers.

</details>

<details>
<summary>Hint 2: two lists of windows</summary>

Each pair of a window for the rows and a window for the columns gives one number for each map.

</details>

## Explanation

If $m$ divides $n$, these are the ordinary windows side by side, and the result is that of [average pooling](vision-pool-average). If not, the windows overlap by up to a pixel or have different lengths, so that all pixels are used and none is left over at the border. Rounding the start down and the end up makes sure of it: window $i + 1$ begins at or before the end of window $i$.

With the size $(1, 1)$, there is a single window, and the result is the mean of each map. Most networks end this way. The number of maps is fixed by the network, so the last linear layer fits for every photo, and a network that was trained with 224 by 224 pixels can be tried with 320 by 320. Often it even gets better.

With a size such as $(7, 7)$, the rough arrangement is kept: what is at the top, what is at the bottom. Two older networks, AlexNet and VGG, need this, since their linear layers expect 7 by 7 or 6 by 6 places. In the detection of objects, the same idea cuts a box of any size out of the features and brings it to 7 by 7.

## Afterwards

<details>
<summary>What does one choose in adaptive pooling, and what follows from it?</summary>

One chooses the size of the result. The windows follow from the size of the input, and are different for each photo.

</details>

<details>
<summary>Why can a network with global average pooling read photos of any size?</summary>

Convolutions work for any size, and the mean of each map is one number, whatever the size of the map is. So the linear layer at the end always gets the same number of inputs.

</details>

<details>
<summary>Do the windows overlap?</summary>

Not if the size of the result divides that of the input. Otherwise some do, so that every pixel is in at least one window.

</details>
