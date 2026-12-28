---
name: dist-loss-scaling-underflow
title: Gradients too small for sixteen bits
tags: [mixed-precision, numerics, training]
difficulty: Intermediate
---

## Statement

Training in 16 bits instead of 32 halves the memory. But the smallest positive number that a `float16` can hold is $6 \cdot 10^{-8}$, and many gradients are smaller. They are stored as 0, and their weights never move.

The way out: multiply the loss by a large number $S$ before going backward. Then every gradient is $S$ times as large and fits. Afterwards one divides by $S$, in 32 bits. What should $S$ be? If it is too small, gradients still vanish. If it is too large, others overflow to infinity. So one finds it during training: let it grow until something overflows, then go back.

Write the class `LossScaler(scale=65536.0, patience=2000)`. Its attribute `scale` is the $S$ to be used for the next step. Its only method is `unscale(grads)`, which takes the gradients of the scaled loss, a `float16` array of any shape:

- If all of them are finite, return the true gradients as `float32`. After `patience` such calls in a row, double `scale` for the next step, and begin to count anew.
- If one of them is infinite or `nan`, return `None`: this step is skipped. Halve `scale`, and begin to count anew.

### Example

One gradient is 2.5, the other one $10^{-8}$, which 16 bits turn into 0. The scaler goes down until 2.5 fits, and the small one is there. After three good steps, it tries again whether more is possible.

```python
np.seterr(over="ignore")
true = np.array([2.5, 1e-8])
print("no scaling:", true.astype(np.float16))
scaler = LossScaler(scale=65536.0, patience=3)
for step in range(7):
    scale = scaler.scale
    grads = scaler.unscale((true * scale).astype(np.float16))
    print(int(scale), grads)
```

```text output
no scaling: [2.5 0. ]
65536 None
32768 None
16384 [2.500000e+00 9.997166e-09]
16384 [2.500000e+00 9.997166e-09]
16384 [2.500000e+00 9.997166e-09]
32768 None
16384 [2.500000e+00 9.997166e-09]
```

### Rules

- The gradients are divided by the scale that they were made with, not by the new one.
- `grads` is not changed. The result is a new `float32` array.
- The tests allow a relative error of `1e-3`, which is what 16 bits can give.

### Hints

<details>
<summary>Hint 1: a division that undoes the work</summary>

What type does a `float16` array have after you divide it by a Python number? What happens to $10^{-8}$ there?

</details>

<details>
<summary>Hint 2: what to remember</summary>

Besides `scale` and `patience`, which number has to survive from one call to the next?

</details>

## Theory

### What fits into sixteen bits

A `float16` has 1 bit for the sign, 5 for the exponent and 10 for the digits. The largest number is 65,504. Full precision ends at $2^{-14} \approx 6 \cdot 10^{-5}$. Below, digits are lost one by one, and the last number before 0 is $2^{-24} \approx 6 \cdot 10^{-8}$.

The derivative is linear. If the loss is multiplied by $S$, then so is every gradient, all the way back:

$$\frac{\partial (S L)}{\partial w} = S\, \frac{\partial L}{\partial w}$$

So a gradient $g$ is safe if $6 \cdot 10^{-5} \le S |g| \le 65504$. With $S = 65536$ this covers gradients from $10^{-9}$ to 1. For a power of two, multiplying and dividing changes only the exponent, so no digit gets lost.

## Explanation

The type is the trap. In NumPy, a `float16` array divided by a Python number is `float16` again. So the small gradients would vanish in the very division that should bring them back. Convert first, then divide.

A skipped step costs little: with a patience of 2000, about one step in 2000 is lost. Using an infinite gradient would cost everything, since all weights would be `nan` afterwards.

PyTorch's `GradScaler` has the same numbers as defaults: 65536, 2000, doubling and halving. If you also [clip the gradients](dl-training-gradient-clipping), do it after unscaling, or the limit means something else in each step.

The weights themselves need more than 16 bits as well. Near 1, the numbers of `float16` lie 0.001 apart, so $1 + 0.0001$ is 1 again, and small steps do nothing. Training keeps a copy in 32 bits and adds the steps there.

The format `bfloat16` has the range of 32 bits, with fewer digits. It needs no loss scaling, which is one reason why most large models use it today.

## Afterwards

<details>
<summary>What is loss scaling for?</summary>

It moves gradients that are too small for 16 bits into the range that they can hold. Afterwards they are divided by the same number in 32 bits.

</details>

<details>
<summary>What does a training loop do when the scaled gradients overflow?</summary>

It skips this step, and makes the scale smaller.

</details>

<details>
<summary>Why does `bfloat16` need no loss scaling?</summary>

It has as many bits for the exponent as `float32`, so small gradients do not vanish.

</details>
