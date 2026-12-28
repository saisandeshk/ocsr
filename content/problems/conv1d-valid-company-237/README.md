---
name: conv1d-valid-company-237
title: A filter that hears what the eye cannot see (conv1d)
tags: [deep-learning, convolution, time-series]
difficulty: Intermediate
---

## Statement

A short signal of known shape is hidden in noise: the echo of a radar, a heartbeat, a word. In the raw curve there is nothing to see. A filter slides along, multiplies what it sees with the shape it looks for, and adds up. Where the shape is, all products are positive and add up. The noise cancels. This is what a one-dimensional convolution does, and networks for sound and for sensors are made of it.

`x` has $C$ channels, for example one for each sensor, and $T$ steps. There are $F$ filters, and each has a row of $K$ weights for every channel:

$$\text{out}_{f,t} = \sum_{c=0}^{C-1} \sum_{k=0}^{K-1} w_{f,c,k}\; x_{c,\; t \cdot \text{stride} + k}$$

- `conv1d(x, w, stride=1)` takes `x`, $(C, T)$, and `w`, $(F, C, K)$. Only places where the whole filter fits count: the result has the shape $(F, L)$ with $L = \lfloor (T - K) / \text{stride} \rfloor + 1$.
- `find(x, shape)` looks for `shape`, $(K,)$, in all channels of `x`. Subtract the mean from the shape, divide it by its length (the root of the sum of squares), and use it as a filter with the same weights for every channel. Return the step where the output is largest, as an `int`.

### Example

First a small one by hand. Then a shape of 60 steps in noise that is louder than itself, in rows with 1, 2, 4 and 8 sensors. How often is it found, in 200 tries?

```python
x = np.array([[1.0, 2.0, 4.0, 7.0, 7.0]])
print(conv1d(x, np.array([[[-1.0, 1.0]], [[1.0, 1.0]]])))

shape = np.sin(np.arange(60) / 3) * np.hanning(60)
for sensors in (1, 2, 4, 8):
    found = 0
    for i in range(200):
        rng = np.random.default_rng(i)
        x, at = rng.normal(size=(sensors, 1000)), int(rng.integers(940))
        x[:, at : at + 60] += shape
        found += abs(find(x, shape) - at) <= 1
    print(sensors, f"{found / 200:.0%}")
```

```text output
[[ 1.  2.  3.  0.]
 [ 3.  6. 11. 14.]]
1 68%
2 94%
4 100%
8 100%
```

### Rules

- The filter is not turned around: its first weight belongs to the first step that it sees. (`np.convolve` turns it around.)
- If the filter is longer than the signal, the result has the shape $(F, 0)$.
- The sum goes over all channels. No loop over the steps of the signal.
- In `find`, of several largest outputs the first counts. The shape is not constant, and fits into the signal.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all windows at once</summary>

`np.lib.stride_tricks.sliding_window_view(x, K, axis=1)` gives all windows of the signal, with the steps of the window as a new last axis. Which shape does it have for `x` with $(C, T)$? How do you take only every second window?

</details>

<details>
<summary>Hint 2: letters for the sum</summary>

The windows have the axes `c t k`, the filters `f c k`. Which axes remain, and which are summed over? `np.einsum` takes the answer as it is.

</details>

## Theory

### Why the noise loses

Let the shape have the length $s = \sqrt{\sum_k s_k^2}$, and let the noise in each step have the spread 1. With a filter of length 1 in the direction of the shape, the output at the right place is $s$, plus noise. The noise in the output has the spread

$$\sqrt{\sum_k w_k^2} = 1$$

whatever $K$ is. So the length of the *whole* shape stands against the noise of a *single* step. In the example no value of the shape is above 1, and $s$ is 3.3. No other filter of length 1 gives more, since a dot product is largest for two arrows with the same direction.

With $C$ sensors, the shape adds up to $C \cdot s$ and the noise to $\sqrt C$. The advantage grows with the root of the number of sensors: 3.3, then 4.7, then 6.7.

## Explanation

The mean is subtracted so that the filter does not react to a signal that is high and nothing else. Its weights add up to 0, and any constant gives the output 0.

What everybody calls a convolution in deep learning is a *correlation* in mathematics. A true convolution turns the filter around first. For a network this makes no difference, because it learns its weights the way they are needed. For a filter that you set yourself, it does, and a shape that is symmetric does not show the mistake.

`torch.nn.functional.conv1d` works like this one, with a batch in front: $(N, C, T)$ and $(F, C, K)$. Its layer adds a bias for each filter. In a network, nobody knows the shapes beforehand. The training finds them, and in the first layer of networks for heart signals one can often recognize pieces of a heartbeat.

In [two dimensions](vision-conv-single-filter) the same filter goes over a picture, and a [causal one](research-tcn-causal-conv1d) sees only the past.

## Afterwards

<details>
<summary>How long is the output of a filter with $K$ weights on $T$ steps, without any padding and with stride 1?</summary>

$T - K + 1$: as many as there are places where the whole filter fits.

</details>

<details>
<summary>Which filter finds a known shape in noise best?</summary>

The shape itself. A dot product with weights of fixed length is largest if both have the same direction.

</details>

<details>
<summary>What is the difference between a convolution in mathematics and the one in deep learning?</summary>

In mathematics the filter is turned around first. In deep learning it is used as it is, which mathematics calls a correlation.

</details>
