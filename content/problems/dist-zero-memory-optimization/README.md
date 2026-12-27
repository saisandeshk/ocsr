---
name: dist-zero-memory-optimization
title: When more GPUs do not help
tags: [distributed, memory, zero, planning]
difficulty: Intermediate
---

## Statement

A model does not fit. Can you make it fit by adding GPUs? With ZeRO, the answer depends on [the stage](research-zero-memory-per-gpu). Of the 16 bytes that training keeps for each weight, some stay on every GPU, and the others are spread over all $N$:

| stage | whole, $a$ | spread, $b$ |
| --- | --- | --- |
| 0 | 16 | 0 |
| 1 | 4 | 12 |
| 2 | 2 | 14 |
| 3 | 0 | 16 |

So a model with $\psi$ weights takes $a \psi + b \psi / N$ bytes on each GPU. Turn this around, in two ways. `memory` is the room on one GPU, in bytes.

- `largest_model(memory, stage, gpus)` returns the largest number of weights that fits.
- `fewest_gpus(psi, memory, stage)` returns the smallest number of GPUs on which a model with `psi` weights fits, or `None` if no number is enough.

### Example

20 billion weights and 80 GB. At stage 1, the part that stays whole fills the memory already, and a million GPUs would not change that.

```python
billion, room = 10**9, 80 * 10**9
print([fewest_gpus(20 * billion, room, stage) for stage in range(4)])
for gpus in (8, 64, 1024):
    print(gpus, [largest_model(room, stage, gpus) // billion for stage in range(4)])
```

```text output
[None, None, 7, 4]
8 [5, 14, 21, 40]
64 [5, 19, 36, 320]
1024 [5, 19, 39, 5120]
```

### Rules

- All arguments are whole numbers, `memory`, `gpus` and `psi` at least 1. Both functions return whole numbers.
- The answers are exact: one weight more does not fit, and one GPU less is not enough. So compute with whole numbers, not with floats.

### Hints

<details>
<summary>Hint 1: get rid of the fraction</summary>

Multiply the condition $a\psi + b\psi / N \le M$ by $N$. Now it can be solved for $\psi$ and for $N$, and everything in it is a whole number.

</details>

<details>
<summary>Hint 2: when is there no answer?</summary>

After $a\psi$, some room may be left for the part that is spread. What if there is none? And what if there is nothing to be spread?

</details>

<details>
<summary>Hint 3: which way to round</summary>

The number of weights is rounded down and the number of GPUs up. `-(-x // y)` rounds up without floats.

</details>

## Theory

### Solving for the number of GPUs

From $a \psi N + b \psi \le M N$ follows

$$N \cdot (M - a \psi) \ge b \psi$$

If $M - a\psi$ is above 0, then $N \ge \frac{b\psi}{M - a\psi}$, and rounding up gives the answer. If it is 0 or less, the left side never grows, however large $N$ gets. So every stage but the last has a largest model, $M / a$, that no number of GPUs can go beyond.

Close to this limit, the price rises fast. At stage 2 with 80 GB, 20 billion weights need 7 GPUs, 35 billion need 49 and 39 billion need 273.

## Explanation

At stage 0, nothing is spread. Either one GPU is enough, or no number is. The formula would divide 0 by something and give 0 GPUs, so the result is kept at 1 at least.

With floats, the answer can be off by one where it matters. `memory` in bytes times the number of GPUs goes beyond $10^{16}$ for large clusters, and there a float no longer has every whole number.

The ZeRO paper has such a table for GPUs with 32 GB, 64 of them. The largest models there have 2, 7.6, 14.4 and 128 billion weights at the four stages. Your function gives these numbers. For a real plan, take the activations and [the layer that is worked on](research-fsdp-memory-per-rank) off the memory first.

## Afterwards

<details>
<summary>At stage 1 of ZeRO, 4 bytes for each weight stay on every GPU. What is the largest model for GPUs with 80 GB, with as many as you like?</summary>

A little under 20 billion weights. With 20 billion, these 4 bytes fill the memory, and there is no room for the slice of the optimizer.

</details>

<details>
<summary>Why is there no such limit at stage 3?</summary>

Nothing stays whole. Everything is spread, so twice as many GPUs hold twice as large a state.

</details>
