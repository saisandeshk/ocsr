---
name: vision-history-vgg-stack
title: Three small filters instead of a large one (VGG)
tags: [deep-learning, computer-vision, convolution]
difficulty: Intermediate
---

## Statement

Before 2014, networks for pictures began with large filters of 11 by 11 or 7 by 7 pixels. VGG used nothing but 3 by 3 and put many of them in a row. Three in a row see as far as one of 7 by 7. Do they also do the same? You find out by merging a row of filters into a single one.

Everything here is about one map. `image` is $(H, W)$, and `kernels` is a list of filters that need not have the same size. Write two functions:

- `stack(image, kernels, relu)` applies one filter after the other, without a frame, so the map shrinks each time. With `relu=True`, a ReLU follows after every filter.
- `merge(kernels)` returns the one filter that gives the same result as all of them in a row without a ReLU. For two filters $a$ and $b$ of sizes $k_a$ and $k_b$, it has the size $k_a + k_b - 1$ in each direction, and

$$m_{uv} = \sum_{p, q} a_{pq}\; b_{u - p,\, v - q}$$

  where the sum runs over all places that exist in both. For more filters, merge again.

`conv2d_single_filter(image, kernel)` is there for you.

### Example

```python
rng = np.random.default_rng(0)
image, kernels = rng.normal(size=(12, 12)), list(rng.normal(size=(3, 3, 3)))
one = merge(kernels)
print("size of the merged filter:", one.shape)
print("weights:", sum(k.size for k in kernels), "against", one.size)
plain, bent = stack(image, kernels, False), stack(image, kernels, True)
merged = conv2d_single_filter(image, one)
print("the same without a ReLU:", np.allclose(merged, plain))
print("the same with a ReLU:", np.allclose(merged, bent))
print(merge([np.ones((3, 3))] * 2).astype(int))
```

```text output
size of the merged filter: (7, 7)
weights: 27 against 49
the same without a ReLU: True
the same with a ReLU: False
[[1 2 3 2 1]
 [2 4 6 4 2]
 [3 6 9 6 3]
 [2 4 6 4 2]
 [1 2 3 2 1]]
```

### Rules

- `kernels` has at least one filter. One filter alone is returned as it is.
- As usual in this field, the filter is laid on the image without turning it around.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: merging is painting</summary>

Every weight $a_{pq}$ paints a copy of $b$, multiplied by it, with the corner at $(p, q)$. Where copies overlap, they are added.

</details>

<details>
<summary>Hint 2: how the sizes come out</summary>

The last copy begins at $k_a - 1$ and is $k_b$ long. So $k_a + k_b - 1$ places are needed.

</details>

## Theory

### Why the merged filter does the same

The first filter gives $y_i = \sum_p x_{i+p}\, a_p$, written here with one axis. The second one reads from $y$:

$$z_i = \sum_q y_{i + q}\, b_q = \sum_q \sum_p x_{i + q + p}\, a_p\, b_q$$

Group the terms by $u = p + q$. The pixel $x_{i+u}$ then has the weight $\sum_p a_p\, b_{u-p}$, and this is $m_u$. Since $a$ and $b$ can be swapped in this sum, the order of the filters does not matter.

### How far a row of filters sees

Each filter of size $k$ adds $k - 1$ pixels. So $n$ filters of 3 by 3 see $1 + 2n$ pixels in each direction: 3, 5, 7, 9.

## Explanation

Without a ReLU, a row of filters is a waste. It can do nothing that a single one could not, and even less: 27 numbers cannot give all filters of 49 numbers. The merged filters are a special kind.

With a ReLU in between, no single filter can replace the row. The network bends its answer three times instead of once, and each layer can build on the patterns that the one before has found. This is the first argument of the VGG paper. The second is the number of weights. For $C$ maps going in and out, one layer of 7 by 7 has $49\, C^2$, and three of 3 by 3 have $27\, C^2$, a bit more than half.

Later networks went on in this direction. Two filters of 3 by 1 and 1 by 3 have 6 weights in place of 9. And [one filter for each map](vision-modern-depthwise-separable) saves most of all. With those, large filters of 7 by 7 have come back, because they cost little there.

## Afterwards

<details>
<summary>How many layers of 3 by 3 see as far as one of 11 by 11?</summary>

Five: $1 + 2 \cdot 5 = 11$.

</details>

<details>
<summary>What does a row of filters without anything in between give?</summary>

One larger filter. A network of such layers alone is a single linear filter, however deep it is.

</details>

<details>
<summary>What are the two gains of three small filters over a large one?</summary>

There are three places for something nonlinear instead of one, and $27\,C^2$ instead of $49\,C^2$ weights.

</details>
