---
name: research-gpipe-bubble-fraction
title: Who waits for whom in a pipeline
tags: [distributed, pipelines, simulation, papers]
difficulty: Intermediate
---

## Statement

A model is cut into *stages*, one on each GPU, and a batch into *micro-batches*, which go through the stages one after the other. Stage $s$ can begin with micro-batch $b$ when two things have happened: the stage before it is done with $b$, and it is itself done with $b - 1$. The first stage only has to wait for itself.

At the beginning, the later stages have nothing to do yet, and at the end, the first ones have nothing left. This idle time is called the *bubble*. If one stage is slower than the others, more idle time is added in the middle.

Take the forward passes only. Stage $s$ needs `seconds[s]` for each micro-batch. Write two functions.

- `finish_times(seconds, micro)` returns an array of the shape $(p, m)$ for $p$ stages and `micro` $= m$ micro-batches: when stage $s$ is done with micro-batch $b$, in seconds from the start.
- `bubble(seconds, micro)` returns which share of the time the GPUs are idle, from 0 to 1. The time runs for all $p$ GPUs, from the start until the last stage is done with the last micro-batch.

### Example

First four equal stages. Then one of them takes twice as long, and all others wait for it.

```python
print(finish_times([1.0, 1.0, 1.0, 1.0], 5))
print(bubble([1.0, 1.0, 1.0, 1.0], 5))
print(finish_times([1.0, 2.0, 1.0, 1.0], 5))
print(round(bubble([1.0, 2.0, 1.0, 1.0], 5), 3))
```

```text output
[[1. 2. 3. 4. 5.]
 [2. 3. 4. 5. 6.]
 [3. 4. 5. 6. 7.]
 [4. 5. 6. 7. 8.]]
0.375
[[ 1.  2.  3.  4.  5.]
 [ 3.  5.  7.  9. 11.]
 [ 4.  6.  8. 10. 12.]
 [ 5.  7.  9. 11. 13.]]
0.519
```

### Rules

- There is at least one stage and one micro-batch, and all times are above 0.
- Between two stages, any number of finished micro-batches can wait.

### Hints

<details>
<summary>Hint 1: one cell of the table</summary>

In which order can you fill the table, so that the two cells that you need are there already? What stands in place of a cell outside the table?

</details>

<details>
<summary>Hint 2: busy and idle</summary>

You know the time from the start to the end, and how many GPUs there are. How long does each of them really work? Everything else is idle time.

</details>

## Theory

### The formula for equal stages

If every stage takes 1 second, stage $s$ is done with micro-batch $b$ at $s + b + 1$, and all is over at $p + m - 1$. Each GPU works for $m$ seconds, so its idle share is

$$1 - \frac{m}{p + m - 1} = \frac{p - 1}{p + m - 1}$$

With 4 stages and 5 micro-batches, this is $3/8$. With 50 micro-batches it is $3/53$, less than 6%. This is why one cuts the batch into many pieces.

### With one slow stage

Behind the slowest stage, micro-batches come out only as fast as it lets them through. The whole takes

$$\sum_s t_s + (m - 1) \cdot \max_s t_s$$

The first part is the way of the first micro-batch through all stages. After that, one more arrives every $\max t_s$ seconds. More micro-batches do not help against this. In the example, the other three stages work at most half of the time, however large $m$ is. What helps is [another way to cut the model](pipeline-parallel).

## Explanation

The simulation has two terms in a maximum, and one of them alone gives a wrong result that looks plausible. Without the first, a stage works on data that have not arrived. Without the second, it does several micro-batches at once.

The backward pass runs through the same stages in the opposite direction, and each part has its own bubble of the same share. The [whole picture](research-gpipe-schedule-steps) is worth drawing once.

The formula leaves out the sending between stages. In a real pipeline, this happens while the GPU computes the next micro-batch, and it costs time only if the micro-batches are very small.

## Afterwards

<details>
<summary>A pipeline has 4 equal stages and 12 micro-batches. What share of the time is idle?</summary>

$(4 - 1) / (12 + 4 - 1) = 3 / 15 = 20\%$.

</details>

<details>
<summary>How can you make the idle share of a pipeline with equal stages smaller?</summary>

With more micro-batches for each step, or with fewer stages.

</details>

<details>
<summary>One stage of a pipeline is twice as slow as the others. Do more micro-batches help?</summary>

Only against the gaps at the start and the end. The other stages still wait half of the time for the slow one.

</details>
