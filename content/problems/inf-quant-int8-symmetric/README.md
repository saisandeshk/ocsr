---
name: inf-quant-int8-symmetric
title: Keep the outlier, or cut it off?
tags: [quantization, numerics, inference]
difficulty: Intermediate
---

## Statement

Seven billion weights take 28 gigabytes in 32 bits. In 8 bits it is 7, and in 4 bits 3.5. So few bits hold only a few whole numbers, from $-127$ to 127 or from $-7$ to 7. One stores for each weight the nearest step of an even ladder, and once for all of them the height of a step, the *scale*:

$$x \approx \text{scale} \cdot q$$

How high should the ladder reach? If it reaches up to the largest weight, a single wild one makes all steps coarse. If it ends earlier, the steps are finer, but whatever lies beyond is cut off.

Write three functions. `x` is a float array of any shape, and `levels` is the largest whole number.

`quantize(x, limit, levels=127)` uses the scale $\text{limit} / \text{levels}$, so that `limit` becomes `levels`. Return the pair of $q$, as an `int8` array with the shape of `x`, and the scale. Values beyond $\pm$`limit` become $\pm$`levels`.

`restore(q, scale)` returns the floats that the whole numbers stand for.

`best_limit(x, limits, levels=127)` tries all numbers in the list `limits`, and returns the one with the smallest mean squared difference between `x` and what is restored.

### Example

Ten thousand ordinary weights, and a single one of 20. In 8 bits it is best to keep it. In 4 bits, the ladder should end at 2.5, and the outlier is cut off.

```python
x = np.random.default_rng(0).normal(size=10_000)
x[0] = 20.0
limits = [2.0, 2.5, 3.0, 4.0, 6.0, 10.0, 20.0]
for levels in (127, 7):
    errors = []
    for limit in limits:
        q, scale = quantize(x, limit, levels)
        errors.append(np.mean((x - restore(q, scale)) ** 2))
    print(levels, best_limit(x, limits, levels), np.round(errors, 4))
```

```text output
127 20.0 [0.0433 0.0326 0.0292 0.0257 0.0198 0.0105 0.0021]
7 2.5 [0.0499 0.0433 0.0447 0.0529 0.081  0.1826 0.6068]
```

### Rules

- Round to the nearest whole number. The tests contain no value exactly in the middle.
- `limit` is positive, and `levels` lies between 1 and 127.
- If several limits are equally good, return the first one.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: what happens at 128</summary>

The type `int8` ends at 127. What does 200 become if you convert first and cut off afterwards?

</details>

<details>
<summary>Hint 2: trying the limits</summary>

For each limit you need one number: how far off is the restored array on average? Then take the limit with the smallest one.

</details>

## Theory

### Two errors, and when to cut

Within the ladder, a value is off by at most half a step, and every error between $-\frac{s}{2}$ and $\frac{s}{2}$ is about equally likely, for a step of $s$. The mean of the squares of such errors is

$$\frac{1}{s} \int_{-s/2}^{s/2} e^2\, de = \frac{s^2}{12}$$

Let the outlier be $M$, among $N$ weights. If the ladder reaches up to $M$, the step is $M / \text{levels}$, and each weight costs $\frac{M^2}{12 \cdot \text{levels}^2}$ on average. If one cuts far below $M$, only the outlier suffers. It costs about $M^2$, or $M^2 / N$ for each weight. So cutting pays if

$$\frac{M^2}{N} < \frac{M^2}{12 \cdot \text{levels}^2} \quad\Longleftrightarrow\quad N > 12 \cdot \text{levels}^2$$

The size of the outlier cancels. For 8 bits, that is one outlier in 193,548 weights, for 4 bits one in 588. That is why the example gives two different answers.

The rule holds as long as a step is not much higher than an ordinary weight. Beyond that, all ordinary weights have become 0, and an even larger outlier cannot make it worse.

## Explanation

With few bits, choosing the limit well is a large part of the art. Usually one tries a hundred limits, as here, or uses a formula for weights that follow a bell curve. The outputs of layers are harder, since they depend on the input. One runs some examples through the model and looks at the range. That is called *calibration*.

The squared error is only a stand-in. What counts is how much the *answers* of the model change. Some outliers matter more than all the rest, and cutting them ruins the model. Then one gives [each row its own scale](inf-quant-per-channel), or keeps the few outliers in 16 bits beside the ladder.

The type `int8` could hold $-128$ as well. It is left out, so that the ladder is the same on both sides, and $-x$ always becomes $-q$.

Converting to `int8` before cutting is a nasty mistake: 200 may silently turn into $-56$, and a large weight changes its sign.

## Afterwards

<details>
<summary>What is the mean squared error of rounding to steps of the size $s$?</summary>

$s^2 / 12$, if the errors are spread evenly.

</details>

<details>
<summary>Why can it be better to cut off an outlier?</summary>

Without it, the steps can be much finer for all others. The fewer levels there are, the sooner this pays.

</details>

<details>
<summary>What does one store for a tensor in 8 bits with a symmetric ladder?</summary>

One byte for each number, and one scale for all of them.

</details>
