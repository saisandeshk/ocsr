---
name: research-gpipe-schedule-steps
title: Draw a whole step of the pipeline
tags: [distributed, pipelines, papers]
difficulty: Beginner
---

## Statement

The best way to understand a pipeline is to draw it: a row for each GPU, a column for each unit of time, and in every cell the micro-batch that is worked on. The gaps in the picture are the time that one has paid for and not used.

GPipe does all forward passes first, and then all backward passes. Every pass of one micro-batch through one of the $p$ stages takes one unit. With $m$ micro-batches:

- **Forward.** Micro-batch $b$ is on stage 0 at time $b$, and one stage further in each unit.
- **Backward.** It begins in the unit after the last forward pass. Micro-batch $b$ is on the last stage $b$ units after that beginning, and then one stage further back in each unit.

Stages, micro-batches and times are counted from 0. Write two functions.

- `timeline(stages, micro)` returns the picture as an array of whole numbers with $p$ rows, and as many columns as units pass until all is done. A cell holds $b + 1$ if stage and time belong to the forward pass of micro-batch $b$, $-(b + 1)$ for its backward pass, and 0 if the GPU is idle.
- `kept(table)` returns an array of the same shape: how many micro-batches' activations each stage has in memory during each unit. A stage has them from the unit of the forward pass until the unit of the backward pass, both included.

### Example

Three stages and four micro-batches. Every stage has to keep all four at some point, and the first one keeps them for the longest time.

```python
table = timeline(3, 4)
print(table)
print(kept(table))
```

```text output
[[ 1  2  3  4  0  0  0  0 -1 -2 -3 -4]
 [ 0  1  2  3  4  0  0 -1 -2 -3 -4  0]
 [ 0  0  1  2  3  4 -1 -2 -3 -4  0  0]]
[[1 2 3 4 4 4 4 4 4 3 2 1]
 [0 1 2 3 4 4 4 4 3 2 1 0]
 [0 0 1 2 3 4 4 3 2 1 0 0]]
```

### Rules

- `stages` and `micro` are at least 1.
- `kept` works for every table of this kind, also if the passes come in another order. Each backward pass stands to the right of its forward pass.
- `kept` does not change the table.

### Hints

<details>
<summary>Hint 1: when is a pass?</summary>

For stage $s$ and micro-batch $b$, write down the time of the forward pass. How long does the whole forward part take? From there on, count the way back from the last stage.

</details>

<details>
<summary>Hint 2: from passes to a level</summary>

A forward pass raises the level by one, and it stays there. That is a running sum along the row. A backward pass lowers it, but only from the next unit on.

</details>

## Theory

### Counting the picture

The last micro-batch enters at time $m - 1$ and needs $p$ units, so the forward part has $m + p - 1$ columns. The backward part is its mirror image and has as many. In each part, every row has $m$ filled cells, so the empty share is

$$\frac{p - 1}{m + p - 1}$$

You can see the gaps as triangles: at the upper left nothing is missing, and the further down, the later a stage begins.

### What the lower picture shows

Doing all forward passes first means that each stage keeps the activations of its whole share of the batch. Cutting the batch into more pieces does not change this, since the pieces together are as large as before. So one can choose $m$ freely to shrink the gaps, but the memory stays.

GPipe's way out is to keep only the input of a stage for each micro-batch, and to compute the activations again right before the backward pass. This costs one more forward pass. [Another order of the passes](dist-pipeline-parallelism) solves the same problem without extra work, and `kept` can show it.

## Explanation

The times are $s + b$ for the forward pass and $(m + p - 1) + (p - 1 - s) + b$ for the backward pass. One can fill the table cell by cell, or for a whole row at once with a slice, since the micro-batches follow each other without a gap.

In `kept`, the running sum of forward passes counts the unit itself. That of backward passes must not, because a backward pass still reads the activations. The trick `np.cumsum(back) - back` is the sum up to the unit before.

Real pipelines have a longer backward part, since a backward pass takes about twice as long as a forward pass. This stretches the right half of the picture. The share of the gaps stays the same.

## Afterwards

<details>
<summary>How many units does the forward part of a pipeline with p stages and m micro-batches take?</summary>

$m + p - 1$. The last micro-batch starts after $m - 1$ units and passes through $p$ stages.

</details>

<details>
<summary>GPipe does all forward passes first. What does this mean for the memory of a stage?</summary>

It keeps the activations of all micro-batches at once, as if the batch had not been cut.

</details>

<details>
<summary>How does GPipe reduce this memory?</summary>

It keeps only the inputs of the stage and computes the activations again right before each backward pass.

</details>
