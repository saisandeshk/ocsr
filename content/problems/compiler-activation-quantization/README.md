---
name: compiler-activation-quantization
title: The slope of a staircase
tags: [quantization, training]
difficulty: Intermediate
---

## Statement

A model that will run in 4 bits can be rounded after its training, and then it is worse than before. Or it can be trained *with* the rounding in place, so that it learns to live with it. But rounding is a staircase: flat everywhere, with jumps in between. Its derivative is 0, so no gradient gets through, and nothing is learned.

The way out is a small lie. On the way forward, the numbers are really rounded. On the way back, one pretends that the staircase was a straight line, and passes the gradient on as it is, except where a number was cut off at the end of the range. This is called the *straight-through estimator*.

Write

- `fake_round(x, scale, levels=7)`: the multiples of `scale` that are nearest to the numbers of `x`, but not beyond `levels * scale` in either direction. The result is a float array.
- `fake_round_backward(grad, x, scale, levels=7)`: the gradient of the loss with respect to `x`, from the gradient `grad` with respect to the result. It is `grad` where $|x| \le \text{levels} \cdot \text{scale}$, and 0 elsewhere.
- `train(w, X, y, scale, lr, steps)`: goes on training a linear model without a constant, whose weights are used in rounded form from now on. It begins with the weights `w`, for instance those of a training without rounding. In each of the `steps`, compute $\hat y = X\, \text{fake\_round}(w)$ and the gradient of the mean squared error with respect to the *rounded* weights, and send it back through the rounding to $w$. Return the rounded weights with the smallest mean squared error of all that occurred, those of the beginning and of the end included.

### Example

The two inputs nearly say the same, so what counts is the sum of the weights, 1.75. The best weights are 1.3 and 0.45, and only whole numbers are allowed.

```python
rng = np.random.default_rng(0)
a = rng.normal(size=500)
X = np.stack([a, a + 0.1 * rng.normal(size=500)], axis=1)
w = np.array([1.3, 0.45])
y = X @ w
after, during = fake_round(w, 1.0), train(w, X, y, scale=1.0, lr=0.01, steps=100)
for v in (after, during):
    print(v, np.mean((X @ v - y) ** 2).round(3))
```

```text output
[1. 0.] 0.581
[1. 1.] 0.067
```

### Rules

- Round with `np.rint`.
- With $N$ rows, the gradient of the mean squared error with respect to $v$ is $\frac2N X^\top (X v - y)$.
- `w` itself is never rounded during the training. Of several equally good weights, the first ones count. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two sets of weights</summary>

There are the fine weights $w$, which collect the small steps, and the rounded ones, which are used. Which of them goes into the prediction, and which one gets the step?

</details>

<details>
<summary>Hint 2: where is the gradient taken?</summary>

The gradient is computed for the rounded weights, since those made the prediction. Then `fake_round_backward` says what of it reaches the fine ones.

</details>

## Theory

### Why the lie works

Replace the staircase by the straight line that runs through the middle of its steps. Rounded and not rounded differ by at most half a step, so the line is a fair description on a larger scale. A step of the training that is smaller than the staircase does not show at once. But the fine weights add up many small steps, and at some point, one of them crosses the border to the next stair.

Without the fine weights, it would not work: a step of 0.01 on a weight of exactly 1 would be rounded away every time.

### Why the gradient is 0 outside

A weight beyond the end of the range is used as the end, wherever it is. Moving it a bit further out changes nothing, so its gradient is truly 0 there. If one passed the gradient on anyway, such weights could drift away without a limit.

## Explanation

Rounding afterwards takes the nearest whole number for each weight. Here, both are rounded down, and the errors add up. The one that was trained with the rounding looks at the *result* and finds the pair whose errors cancel, as [GPTQ](research-gptq-quantize) does with a calculation.

A weight that sits near a border goes up and down between two stairs until the end. That is why the best weights are kept, and not the last ones.

Libraries write the trick in one line: `x + (round(x) - x).detach()`. Forward, that is `round(x)`. Backward, the bracket counts as a constant, and what is left is `x`.

Training with rounded numbers is expensive, because it is a training. One does it when a few points of quality count and the model will run a million times, as on a phone. Activations are rounded in the same way, with a scale from [a look at typical data](systems-perf-quantize-float32-to-int8).

## Afterwards

<details>
<summary>Why can one not train through a rounding as it is, and what does one do in its place?</summary>

The derivative of a staircase is 0, so no gradient passes. The straight-through estimator rounds on the way forward and passes the gradient on unchanged on the way back.

</details>

<details>
<summary>Why does one keep fine weights beside the rounded ones?</summary>

The steps of a training are much smaller than a stair. The fine weights collect them until one crosses the border to the next stair.

</details>
