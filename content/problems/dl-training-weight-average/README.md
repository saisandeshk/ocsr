---
name: dl-training-weight-average
beside: dl-training-adamax
title: Better than the last weights is the average of the last weights (EMA)
tags: [optimization, training]
difficulty: Intermediate
---

## Statement

At the end of a training, the weights do not stand still. Every batch pushes them a little, and they tremble around the place where they should be. The last weights are one random moment of this trembling. The mean of the last thousand moments lies much closer to the middle, and costs nothing but a second copy. Models that make pictures are nearly always used with such averaged weights.

One keeps no thousand copies, but a running mean, an *exponential moving average*:

$$\bar w \leftarrow d\, \bar w + (1 - d)\, w$$

With a decay $d = 0.999$, it looks back over about a thousand steps. There is a trap at the start. If the average begins with the random first weights, a good part of them is still in there after a thousand steps. So the decay is small at first. In update number $t$, counted from 1, it is

$$d_t = \min\left( d,\; \frac{t - 1}{t} \right)$$

Write a class `WeightAverage`.

- `WeightAverage(decay)` begins without any weights.
- `update(weights)` takes the present weights of the network, a list of arrays, after each step of the training.
- `average()` returns the averaged weights, a list of new arrays in the same order.

The training goes on from its own weights, and never from the average.

### Example

200 weights in a noisy valley. The loss of the last weights, and of the average with two decays, after 10 to 5,000 steps.

```python
rng, steep = np.random.default_rng(0), np.geomspace(0.1, 1, 200)

def loss(w):
    return 0.5 * (steep * w**2).sum()

w = np.ones(200)
short, long = WeightAverage(0.9), WeightAverage(0.999)
print(" step   last  d=0.9  d=0.999")
for t in range(1, 5001):
    w -= 0.1 * (steep * w + rng.normal(size=200))
    short.update([w])
    long.update([w])
    if t in (10, 100, 1000, 5000):
        others = loss(short.average()[0]), loss(long.average()[0])
        print(f"{t:5} {loss(w):6.2f} {others[0]:6.2f} {others[1]:8.2f}")
```

```text output
 step   last  d=0.9  d=0.999
   10  18.43  24.59    24.59
  100   5.18   3.87     4.13
 1000   4.48   3.16     0.43
 5000   5.34   3.74     0.19
```

### Rules

- `average()` before the first update raises a `ValueError`.
- The optimizer may change its arrays in place, as the example does. The average must not change with them.
- What `average()` returns belongs to the caller. Changing it does not change the average.
- The number of arrays and their shapes stay the same from update to update. The arrays hold floats.

### Hints

<details>
<summary>Hint 1: what does the first update do?</summary>

What is $d_1$? And what are $d_2$ and $d_3$? Write down the average after three updates.

</details>

<details>
<summary>Hint 2: the same array, or a copy</summary>

If the first update keeps the array that it was given, then `w -= ...` changes the average as well. Where does a new array come into being by itself, and where does it not?

</details>

## Theory

### A plain mean first, a sliding one later

With $d_t = \frac{t-1}{t}$, the update is $\bar w_t = \frac{(t-1)\, \bar w_{t-1} + w_t}{t}$: the ordinary mean of everything so far. For $d = 0.999$, this lasts a thousand steps. Then $d_t$ stays at 0.999, and old weights fade away. After 693 further steps, a weight counts half, since $0.999^{693} = \frac12$.

Without the small start, the first weights would have the share $0.999^t$. After 1,000 steps this is 37% of something random.

### How much noise is left

Near the minimum, a weight $w$ with the curvature $a$ and the learning rate $\eta$ keeps the part $\rho = 1 - \eta a$ of its deviation in each step, and gets new noise. For such a sequence, one can compute what an average with the decay $d$ leaves of its variance:

$$\frac{1 - d}{1 + d} \cdot \frac{1 + d\rho}{1 - d\rho}$$

For $\rho = 0.95$, a decay of 0.9 leaves 67%, 0.99 leaves 16%, and 0.999 leaves 2%. A short average does not help much, because neighboring moments are nearly the same.

### The price

While the weights still travel, the average lags behind, by about $\frac{1}{1 - d}$ steps. In the example, the average is *worse* than the last weights after 10 steps. A decay of 0.9999 is only good for a run with many times 10,000 steps.

## Explanation

A learning rate that falls to 0 calms the trembling too, and at the end both arrive at about the same place. The average has an advantage: there is a good model at any time, without having to decide when the rate should fall. It also hits wide valleys better, since it is the middle of many points and not one at the edge.

Two things are forgotten most often. One evaluates with the averaged weights, and trains on with the others: two sets, and a mistake in the exchange is noticed late. And if there is [batch norm](dl-training-batchnorm), its stored means and variances belong to the last weights. They have to be averaged too, or measured again.

PyTorch has `torch.optim.swa_utils.AveragedModel`. [Lookahead](research-lookahead-trajectory) also averages, but lets the training go on from there.

## Afterwards

<details>
<summary>Why are averaged weights often better than the last ones?</summary>

The last ones tremble around the minimum because every batch is a bit different. In the mean over many steps, this noise cancels.

</details>

<details>
<summary>What goes wrong if the average starts with the first weights and a decay of 0.999?</summary>

After 1,000 steps, 37% of the random first weights are still in it. One starts with a small decay, or divides the start out.

</details>

<details>
<summary>With which weights does the training go on, and with which is the model used?</summary>

The training goes on with its own, the last ones. The averaged ones are for measuring and for use.

</details>
