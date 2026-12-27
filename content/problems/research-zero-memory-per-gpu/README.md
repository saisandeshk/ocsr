---
name: research-zero-memory-per-gpu
title: The lowest stage that fits
tags: [distributed, memory, zero, papers]
difficulty: Beginner
---

## Statement

For each weight of a model, training with Adam keeps 16 bytes:

| | bytes |
| --- | --- |
| the weight in 16 bits | 2 |
| its gradient in 16 bits | 2 |
| the optimizer: an exact copy of the weight, $m$ and $v$, in 32 bits each | 12 |

In ordinary data parallelism, stage 0, each of the $N$ GPUs holds all of this. ZeRO spreads it. Stage 1 spreads the optimizer, stage 2 the gradients as well, and stage 3 the weights too. What is spread takes one $N$th on each GPU, and the rest stays whole.

A higher stage saves more memory. The third one, however, has to fetch the weights for each layer again and again, and so has more traffic. So one takes the lowest stage that fits.

Write two functions. `psi` is the number of weights.

- `zero_memory_per_gpu(psi, N, stage)` returns the bytes on each GPU.
- `lowest_stage(psi, N, memory)` returns the lowest stage for which these bytes fit into `memory` bytes, or `None` if no stage does.

### Example

A model with 7 billion weights on GPUs with 24 GB for it.

```python
for N in (1, 4, 8, 64):
    sizes = [zero_memory_per_gpu(7e9, N, stage) / 1e9 for stage in range(4)]
    print(N, [round(s, 1) for s in sizes], lowest_stage(7e9, N, 24e9))
```

```text output
1 [112.0, 112.0, 112.0, 112.0] None
4 [112.0, 49.0, 38.5, 28.0] None
8 [112.0, 38.5, 26.2, 14.0] 3
64 [112.0, 29.3, 15.5, 1.8] 2
```

### Rules

- `N` is at least 1, and `stage` is 0, 1, 2 or 3.
- The bytes are not rounded. Exactly as many as there is room for do fit.

### Hints

<details>
<summary>Hint 1: two groups</summary>

At each stage, some of the 16 bytes stay whole and the others are divided by $N$. Write down both numbers for the four stages.

</details>

## Theory

### Where the savings end

At stage 1, 4 bytes stay whole. With ever more GPUs, the memory falls from 16 bytes for each weight to 4 and not below: a factor of 4 at most. At stage 2, 2 bytes stay, a factor of 8. Only stage 3 has nothing that stays, and falls as $16 / N$.

So for a small number of GPUs, the stages differ little, and for a large number a lot. The authors give a table for a model with a trillion weights. On 1,024 GPUs, it needs 16,000 GB on each at stage 0, 4,011 GB at stage 1, 2,013 GB at stage 2 and 15.6 GB at stage 3.

### What this does not count

These bytes are the state that lies in memory all the time. On top come the activations of the forward pass, which do not shrink with $N$ at all, and at stages 2 and 3 [the layer that is being worked on](research-zero-shard-size), which has to be there as a whole. So a plan has to leave room for them.

## Explanation

The table in the code has one pair for each stage: whole and spread. Four `if` branches do the same, but the pairs show at a glance that they always add up to 16.

On one GPU, all stages are equal, as they should be. That is a good test for such a formula.

Stages 1 and 2 cost no more traffic than ordinary data parallelism. Stage 3 fetches all weights for the forward pass and once more for the backward pass, and sends half as much again in total. This is why stage 2 is worth asking for before stage 3.

## Afterwards

<details>
<summary>How many bytes does training with Adam in mixed precision keep for each weight, and which part is the largest?</summary>

16 bytes: 2 for the weight, 2 for the gradient and 12 for the optimizer.

</details>

<details>
<summary>By which factor can stage 1 of ZeRO shrink the state at most, and why?</summary>

By 4. The weights and gradients, 4 of the 16 bytes, stay whole on each GPU.

</details>

<details>
<summary>Why not always use stage 3?</summary>

It has to fetch the weights of every layer from the other GPUs, in the forward and in the backward pass. That is more traffic than at the other stages.

</details>
