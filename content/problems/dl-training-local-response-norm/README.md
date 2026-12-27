---
name: dl-training-local-response-norm
title: A window that slides over the channels
tags: [deep-learning, normalization, sliding-window]
difficulty: Intermediate
---

## Statement

AlexNet let neighboring channels compete: where one channel responds strongly, the ones beside it are turned down. Batch normalization has replaced this layer since. What remains worth learning is how it is computed, because a sum over a window that slides along an axis turns up everywhere, from convolutions to moving averages.

Write `local_response_norm(x, k=2.0, alpha=1e-4, beta=0.75, n=5)` for `x` of shape `(N, C, H, W)`. Every number is divided by something made from the numbers at the same place in the channels around it:

$$y_c = \frac{x_c}{\left( k + \alpha \sum_{j} x_j^2 \right)^{\beta}} \qquad j \text{ from } c - h \text{ to } c + h, \quad h = \lfloor n / 2 \rfloor$$

Channels that do not exist, before the first and after the last, count as nothing.

```text
channel     0   1   2   3   4   5         n = 3, so h = 1
c = 0      [■   ■]                        two channels
c = 1      [■   ■   ■]
c = 4                  [■   ■   ■]
c = 5                      [■   ■]        two again
```

### Example

One place in five channels. The strong channel in the middle holds its neighbors down, and the outer two do not see it.

```python
x = np.array([1.0, 1.0, 10.0, 1.0, 1.0]).reshape(1, 5, 1, 1)
y = local_response_norm(x, k=1.0, alpha=1.0, beta=0.5, n=3)
print(y.ravel().round(3))
```

```text output
[0.577 0.099 0.985 0.099 0.577]
```

### Rules

- Raise a `ValueError` if `k`, `alpha`, `beta` or `n` is not positive.
- `n` may be larger than the number of channels.
- Write it without a loop. The tests look for `for` and `while`.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: the ends</summary>

At the first and the last channels the window sticks out. What could you put there so that every channel has a full window, and no sum changes?

</details>

<details>
<summary>Hint 2: all windows at once</summary>

`np.lib.stride_tricks.sliding_window_view(a, width, axis=1)` returns all windows along axis 1. The numbers of a window lie on a new axis at the end. What is left to do with that axis?

</details>

<details>
<summary>Hint 3: another way</summary>

With running totals along the channels, the sum of a window is one total minus another. `np.cumsum` gives the totals. This needs no more work for a wide window than for a narrow one.

</details>

## Explanation

`np.pad` adds `h` channels of zeros on both sides, and then every channel has a window of the same length. `sliding_window_view` copies nothing: it is a view that shows the same memory many times over, and only the sum costs something.

The version with `np.cumsum` takes the same time for every `n`. Its weakness is the subtraction: behind a very large number, the total has no digits left for the small ones, and their sum comes out as 0. For the five channels of AlexNet the direct sum is the better choice.

`torch.nn.LocalResponseNorm` divides $\alpha$ by `n`, so its $\alpha$ belongs to the mean of the window and not to the sum. To get the numbers of the paper from it, multiply $\alpha$ by `n`. With the values of AlexNet, `alpha=1e-4` and `n=5`, you would pass `alpha=5e-4`.

## Afterwards

<details>
<summary>How do you sum over a sliding window without a loop?</summary>

Pad the ends with zeros, take all windows with `sliding_window_view`, and sum over the new last axis. Or take differences of running totals from `np.cumsum`.

</details>

<details>
<summary>What is the weakness of running totals?</summary>

They are differences of large numbers. After a huge value the small ones that follow are lost in rounding.

</details>

<details>
<summary>You move a formula with a constant from a paper to a library, and the numbers differ slightly. What do you look at first?</summary>

How the library defines the constant. In local response norm, PyTorch divides $\alpha$ by the length of the window, and the paper does not.

</details>
