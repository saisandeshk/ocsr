---
name: systems-perf-loss-scaling
title: "Loss scaling: lift the gradients over the edge"
tags: [mixed-precision, optimization, training]
difficulty: Intermediate
---

## Statement

In [float16](systems-perf-fp16-bf16-representable-range), everything below $6 \cdot 10^{-8}$ is 0. Many gradients are that small, and the weights behind them would never learn. The way out: multiply the loss by a large number before the backward pass. All gradients then get larger by the same factor, and at the end you divide it out again. How large should it be? As large as it can be without an overflow, and that is found by trying.

- `scale_loss(loss, scale)` returns the loss times the scale.
- `has_inf_or_nan(gradients)` says whether any number in a list of arrays is infinite or `nan`. It returns a `bool`.
- `unscale_gradients(gradients, scale)` returns a new list with the gradients divided by the scale.
- `next_scale(scale, good_steps, overflowed, growth_interval=2000)` returns the scale for the next step, and how many steps in a row have gone well:

| what happened | new scale | new `good_steps` |
|---|---|---|
| an overflow | half of it | 0 |
| the step went well | the same | one more |
| it was the last of `growth_interval` good ones in a row | twice as much | 0 |

### Example

Three gradients as a backward pass in float16 returns them. Without a scale, the smallest one is 0. With 2048, all three survive. With 65 536, the largest one is too large.

```python
exact = np.array([3e-9, 2e-6, 1.5])
print(exact.astype(np.float16))
for scale in (2048.0, 65536.0):
    with np.errstate(over="ignore"):
        scaled = (exact * scale).astype(np.float16)
    print(scale, has_inf_or_nan([scaled]))
    print(unscale_gradients([scaled], scale)[0])
```

```text output
[0.0e+00 2.0e-06 1.5e+00]
2048.0 False
[2.9976945e-09 2.0004809e-06 1.5000000e+00]
65536.0 True
[2.9995135e-09 2.0004809e-06           inf]
```

### Rules

- The gradients arrive in float16. Divided in float16, the small ones would be 0 again. So `unscale_gradients` returns float32, and float64 for gradients that are float64.
- The arrays and the list that are passed in stay as they were.
- An empty list has no `inf`.

### Hints

<details>
<summary>Hint 1: which type does the quotient have?</summary>

What is `(np.ones(1, np.float16) / 65536.0).dtype`? What has to happen before the division?

</details>

<details>
<summary>Hint 2: one test for both</summary>

NumPy has a function that is true for ordinary numbers and false for `inf`, `-inf` and `nan`. What do you want to know about all numbers of all arrays?

</details>

<details>
<summary>Hint 3: three cases</summary>

Ask for the overflow first. If there was none, count the step. Only then can you say whether the row is full.

</details>

## Theory

### Why the loss, and not the gradients

The gradient of $s \cdot L$ is $s$ times the gradient of $L$, for every weight and also for every intermediate value on the way back. If the gradients were multiplied only at the end, they would already be 0. The factor has to be in from the start, and the loss is where the backward pass starts.

## Explanation

A single `inf` makes the whole step worthless, because it would go into the weights and stay there. So the order in a training loop is: backward pass, look for `inf` and `nan`, and if there is one, skip the step and halve the scale. Otherwise divide, clip if you want to, and update.

The scale goes up slowly and down at once. A step that is lost now and then costs little, and in return the scale always stays near the largest one that works. PyTorch's `GradScaler` does it with the same numbers: it starts with 65 536, halves on an overflow, and doubles after 2000 good steps.

Clip the gradients after dividing. Before, their norm is too large by the scale, and all of them would be cut down.

With bfloat16 none of this is needed, since it has the range of float32.

## Afterwards

<details>
<summary>What is loss scaling good for?</summary>

It keeps small gradients from becoming 0 in float16. The loss is multiplied before the backward pass, and the gradients are divided by the same number afterwards.

</details>

<details>
<summary>What happens in a step with an overflow?</summary>

The weights are not updated, and the scale is halved. The next step tries again.

</details>

<details>
<summary>Where does gradient clipping belong when the loss is scaled?</summary>

After the division by the scale. Before it, the norm is too large by this factor.

</details>
