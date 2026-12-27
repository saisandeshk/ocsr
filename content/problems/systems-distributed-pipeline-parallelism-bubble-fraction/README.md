---
name: systems-distributed-pipeline-parallelism-bubble-fraction
title: How finely to cut the batch
tags: [distributed, pipelines, planning]
difficulty: Beginner
---

## Statement

In a pipeline with $p$ stages, a batch is cut into $m$ micro-batches. With more of them, the GPUs [are idle for a smaller share of the time](research-gpipe-bubble-fraction). So why not cut the batch into single examples?

Because every micro-batch has a fixed price: kernels are launched, a message is sent, and small matrices use a GPU badly. Say that a stage needs $t$ seconds for the arithmetic of the whole batch, and $h$ seconds more for each micro-batch, no matter how small it is. Then one micro-batch takes $t / m + h$ on a stage, and the whole batch is through after

$$T(m) = (m + p - 1) \left(\frac{t}{m} + h\right)$$

Write two functions.

- `step_seconds(stages, micro, t, h)` returns $T(m)$ for `micro` $= m$.
- `best_micro(stages, batch, t, h)` returns the number of micro-batches with which this is smallest. All micro-batches have to have the same number of examples, so it has to divide `batch`.

### Example

Eight stages and 64 examples. In one piece, seven of eight GPUs always wait. In single examples, the fixed price is paid 64 times.

```python
for m in (1, 4, 16, 32, 64):
    print(m, round(step_seconds(8, m, 6.4, 0.1), 2))
print(best_micro(8, 64, 6.4, 0.1))
```

```text output
1 52.0
4 18.7
16 11.5
32 11.7
64 14.2
16
```

### Rules

- `stages`, `micro` and `batch` are whole numbers and at least 1. `t` is above 0 and `h` at least 0.
- If several numbers are equally good, take the smallest.

### Hints

<details>
<summary>Hint 1: which numbers are possible?</summary>

Only those that divide the batch without a rest. For a batch of 64 there are seven.

</details>

<details>
<summary>Hint 2: the smallest of several</summary>

`min` with a `key` returns the first of equal ones. So in which order should the candidates come?

</details>

## Theory

### Where the best number lies

Multiply out:

$$T(m) = t + (p - 1) h + \underbrace{\frac{(p - 1)\, t}{m}}_{\text{bubble}} + \underbrace{m\, h}_{\text{fixed price}}$$

The first two terms do not depend on $m$. The third falls with $m$ and the fourth grows. A sum of the form $a / m + h m$ is smallest where both parts are equal, that is at

$$m^* = \sqrt{\frac{(p - 1)\, t}{h}}$$

For the example, this is $\sqrt{7 \cdot 6.4 / 0.1} \approx 21$. It is no divisor of 64, and of its two neighbors, 16 is a little better than 32.

More stages ask for more micro-batches, but only with the root: with four times as many stages, about twice as many.

### Flat at the bottom

Near its lowest point, the curve is flat. 16 and 32 differ by less than 2%. If something else speaks for one of them, such as the memory for activations, it may decide.

## Explanation

The formula gives a number between the candidates, and rounding it to the nearest divisor can pick the wrong one. Trying all divisors is safe and costs nothing, since even a batch of a million examples has at most a few hundred.

With $h = 0$, the best answer is always the largest number, one example in each micro-batch. A model of a cost that has no counterweight always gives such an extreme answer. That is a sign that something is missing in it.

In practice, the batch is often set first, by [what is good for training](research-goyal-warmup), and divided among several pipelines that run side by side. Then few examples are left for each, and the number of stages is what one has to keep small.

## Afterwards

<details>
<summary>Why does one not cut the batch of a pipeline into as many pieces as possible?</summary>

Every micro-batch has a fixed price, for launching kernels and sending messages. With very many, this outweighs the shorter waiting.

</details>

<details>
<summary>A cost has the form a / m + b · m. Where is it smallest?</summary>

Where both parts are equal, at $m = \sqrt{a / b}$.

</details>
