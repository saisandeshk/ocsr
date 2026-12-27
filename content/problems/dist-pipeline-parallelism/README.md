---
name: dist-pipeline-parallelism
title: One forward, one backward
tags: [distributed, pipelines, scheduling]
difficulty: Intermediate
---

## Statement

In a pipeline of GPUs, each *stage* has some layers of the model, and a batch goes through in small pieces, the *micro-batches*. For every micro-batch, a stage does a forward pass, keeps the activations, and frees them after the backward pass. If all forward passes come first, every stage has to keep the activations of the whole batch.

The *1F1B* schedule lets the backward passes begin as early as possible. Stage $s$ of $p$, counted from 0, handles $m$ micro-batches, always in the order 0, 1, 2 and so on:

1. **Warm up.** $p - s - 1$ forward passes, but not more than $m$. By then, the first micro-batch has reached the last stage.
2. **Alternate.** One forward pass, then one backward pass, until no forward pass is left.
3. **Drain.** The backward passes that are left.

Write two functions. A pass is a pair: `("F", i)` for the forward pass of micro-batch `i`, `("B", i)` for its backward pass.

- `schedule(stages, micro)` returns a list with the passes of each stage in order, from the first stage to the last.
- `most_kept(passes)` takes the list of one stage and returns the largest number of micro-batches whose activations it has to keep at the same time. A forward pass adds one, and a backward pass frees one when it is over.

### Example

Three stages and four micro-batches. The last stage turns every micro-batch around at once. The first one has to keep three.

```python
for passes in schedule(3, 4):
    print(" ".join(f"{kind}{i}" for kind, i in passes), "keeps", most_kept(passes))
```

```text output
F0 F1 F2 B0 F3 B1 B2 B3 keeps 3
F0 F1 B0 F2 B1 F3 B2 B3 keeps 2
F0 B0 F1 B1 F2 B2 F3 B3 keeps 1
```

### Rules

- `stages` and `micro` are whole numbers and at least 1. There can be fewer micro-batches than stages.
- `most_kept` works for any order of passes in which each backward pass comes after its forward pass. An empty list keeps 0.

### Hints

<details>
<summary>Hint 1: how many of each?</summary>

In the end, a stage has $m$ forward and $m$ backward passes. If $w$ forward passes belong to the warmup, how often does it alternate, and how many backward passes are left?

</details>

<details>
<summary>Hint 2: which backward pass comes next?</summary>

They come in order too. In the alternating part, forward pass $w + k$ is followed by backward pass $k$.

</details>

<details>
<summary>Hint 3: the largest number</summary>

Walk through the passes with a counter and remember its highest value. A backward pass still needs its activations while it runs, so when do you count down?

</details>

## Theory

### How much a stage has to keep

After the warmup, a stage has $w = p - s - 1$ micro-batches in memory. Each forward pass adds one, and the backward pass after it takes one away. So it never keeps more than

$$w + 1 = p - s$$

This does not depend on $m$. With all forward passes first, it would be $m$. For 8 stages and 64 micro-batches, the first stage keeps 8 instead of 64, and the last one keeps 1.

This is what makes many micro-batches possible, and one wants many, because the [idle time of a pipeline](research-gpipe-bubble-fraction) shrinks with their number.

### What stays the same

1F1B does not finish any earlier. The passes are only in another order, and the first and last micro-batches still leave gaps at the ends. It saves memory and not time.

## Explanation

With fewer micro-batches than the warmup asks for, all forward passes belong to the warmup, and the middle part is empty. `min` takes care of this.

The number for the last stage shows the idea: it has nobody to wait for, so it computes the loss and starts back at once.

An order that is right for one stage can still block the whole pipeline, if two stages wait for each other. Here this cannot happen. When stage $s$ has done its warmup and one more forward pass, stage $s + 1$ has all it needs to send its first gradient back.

Megatron-LM and PyTorch's `pipelining` package both offer this schedule. A variant gives each GPU several short stages that lie apart in the model. It has smaller gaps, and has to send more often.

## Afterwards

<details>
<summary>What does the 1F1B schedule save, compared with doing all forward passes first?</summary>

Memory for activations. A stage keeps at most as many micro-batches as there are stages from it to the end, instead of all of them.

</details>

<details>
<summary>In a pipeline with 8 stages, which stage has to keep the most activations, and how many?</summary>

The first one, with 8 micro-batches. It has to wait the longest for the gradient to come back.

</details>

<details>
<summary>Is a step with 1F1B faster than one with all forward passes first?</summary>

No. The idle time at the start and the end is the same.

</details>
