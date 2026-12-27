---
name: research-fsdp-memory-per-rank
title: The memory of a GPU through one step
tags: [distributed, memory, training]
difficulty: Intermediate
---

## Statement

You divide 16 bytes for each weight by the number of GPUs, the result fits well, and the training still stops with "out of memory". The formula counts only what lies in memory all the time. What comes and goes in a step is often much larger. Follow it.

The model is spread over `world` GPUs in the way of FSDP, unit by unit. Unit $i$ has `units[i]` weights, and its forward pass leaves activations of `activations[i]` bytes on each GPU, which the backward pass needs.

A GPU always holds its shard of every unit, with 16 bytes for each weight in it. A shard of unit $i$ has `units[i] / world` weights, rounded up. On top of that:

- **Forward**, from the first unit to the last. While unit $i$ is computed, all its weights are there as a whole, in 16 bits (2 bytes each). So are its own activations and those of all units before it.
- **Backward**, from the last unit to the first. While unit $i$ is computed, all its weights are there as a whole, and a whole gradient of the unit, both in 16 bits. So are its own activations and those of all units before it. Those of the later units are gone.

Write `memory_through_step(units, activations, world)`. It returns the bytes in memory at each of these moments as a list: one for each unit of the forward pass, then one for each unit of the backward pass, in the order of time.

### Example

Three units with 100 weights on 4 GPUs. The state takes 1,200 bytes all the time. The peak is where the backward pass begins.

```python
trace = memory_through_step([100, 100, 100], [500, 500, 500], 4)
print(trace)
print(max(trace))
```

```text output
[1900, 2400, 2900, 3100, 2600, 2100]
3100
```

### Rules

- `units` and `activations` have the same length, at least 1. All numbers are whole, and so are the results.
- Every unit is cut into shards on its own.
- Neither list is changed.

### Hints

<details>
<summary>Hint 1: three parts</summary>

Each entry is a sum of three things: the state, which never changes, what the unit at work needs, and the activations that are there. Which of them depend on the direction?

</details>

<details>
<summary>Hint 2: the activations</summary>

At unit $i$, the same activations are in memory on the way forward and on the way back. A running sum gives them for all units.

</details>

## Theory

### Which part to shrink

The three parts react to different things.

| | shrinks with |
| --- | --- |
| state | more GPUs |
| the unit at work | smaller units |
| activations | smaller batches, or computing them again in the backward pass |

A plan that only adds GPUs works on the first line. With 70 billion weights on 1,024 GPUs, the state is about 1.1 GB, while the activations for one text of a few thousand tokens can take many times that. Then the next step is not another GPU. It is *activation checkpointing*, which keeps only the input of each unit and computes the rest again when the backward pass gets there.

### Where the peak is

For equal units, it lies at the start of the backward pass: all activations are still there, and the first gradient has come. With units of different sizes, it can lie elsewhere, for example at a large table of embeddings that is the last to be handled.

## Explanation

`itertools.accumulate` or `np.cumsum` gives the activations for both directions, the second time read from the end.

Real programs hold a little more. FSDP [fetches the next unit](research-fsdp-shard-numel) while this one is at work, which adds a second set of weights. A gradient may still be on its way to the other GPUs when the next one is computed. And an allocator cannot use every gap between two tensors. `torch.cuda.max_memory_allocated()` tells the real peak, and `torch.cuda.memory._record_memory_history()` a whole curve like this one.

## Afterwards

<details>
<summary>At which moment of a training step does a GPU need the most memory, if all layers are alike?</summary>

At the start of the backward pass. All activations are still in memory, and the first gradient is added.

</details>

<details>
<summary>A model spread over many GPUs runs out of memory. The state takes only a tenth of it. What helps, and what does not?</summary>

A smaller batch or activation checkpointing helps, since the activations take the room. More GPUs only shrink the state further.

</details>
