---
name: perf-i-o-bottleneck
title: Is the GPU waiting for its data?
tags: [performance, data]
difficulty: Intermediate
---

## Statement

A batch of pictures has to be read from the disk, unpacked and cut before the GPU can learn from it. That takes 0.3 seconds, and the GPU needs 0.1 for a step. So it waits two thirds of the time, and that is an expensive way to wait. The remedy is a team: several *workers* load batches at the same time, and they load some of them ahead, before anybody asks.

Write `epoch(loads, step, workers, ahead)`. `loads` holds the seconds that each batch takes to load, `step` is how long the GPU works on one. It returns the pair of the time until the GPU is done with all batches, and how long it had to wait in that time.

- Everything begins at time 0. The batches are handed out in their order: each one goes to the worker that is free first. A worker loads one batch at a time.
- At most `ahead` batches are on their way or ready. A worker may begin batch $i$ only when the GPU has taken batch $i - \text{ahead}$.
- The GPU takes the batches in their order too, each as soon as it is ready and the step before is done. Waiting for the first one counts.

### Example

First, every batch takes 0.3 seconds. Then 0.2 seconds, but every twentieth takes 2, as on a disk that others use as well. The mean is about the same. With hiccups, three workers are no longer enough, unless there is a stock.

```python
steady = [0.3] * 100
rough = [2.0 if i % 20 == 10 else 0.2 for i in range(100)]
for loads in (steady, rough):
    for workers, ahead in ((1, 1), (2, 2), (3, 3), (3, 24)):
        time, waited = epoch(loads, 0.1, workers, ahead)
        print(workers, ahead, f"{time:5.1f} s, waited {waited:4.1f}")
```

```text output
1 1  30.1 s, waited 20.1
2 2  15.2 s, waited  5.2
3 3  10.3 s, waited  0.3
3 24  10.3 s, waited  0.3
1 1  29.1 s, waited 19.1
2 2  19.2 s, waited  9.2
3 3  18.7 s, waited  8.7
3 24  11.6 s, waited  1.6
```

### Rules

- `workers` and `ahead` are at least 1. With fewer batches ahead than workers, some workers have nothing to do.
- Without batches, both numbers are 0.
- An epoch can have 100,000 batches. Go from batch to batch, and not through time in small steps.

### Hints

<details>
<summary>Hint 1: when does a worker begin?</summary>

There are two reasons for it to wait: no worker is free, and too many batches are ahead. For both you need to know a time that has been computed before.

</details>

<details>
<summary>Hint 2: when does the GPU take it?</summary>

When it is ready and the last step is done, so at the later one of two times.

</details>

<details>
<summary>Hint 3: who is free first?</summary>

A heap of the times at which the workers are free has the earliest one on top.

</details>

## Theory

### Enough workers, and a stock

If loading takes $L$ seconds on average and a step $S$, then $w$ workers bring $w / L$ batches per second, and the GPU uses $1 / S$. So at least $L / S$ workers are needed, here three. With fewer, the GPU waits however large the stock is, since it runs empty sooner or later.

With enough workers for the average there is still the matter of the exceptions. A batch that takes 2 seconds holds up all that come after it, because the order is kept. A stock of 20 batches lasts for exactly these 2 seconds, and then the GPU does not notice. The workers have to be a little faster than the GPU, though, or the stock is never filled again.

## Explanation

The times follow from each other: the beginning of a batch from the moment when an earlier one was taken, and the moment when the GPU takes it from its loading. So one pass over the batches is enough, without a clock.

In PyTorch these are the arguments `num_workers` and `prefetch_factor` of a `DataLoader`. The second is counted for each worker, so `ahead` is their product, and the usual value of 2 gives a small stock. More of it costs memory: every batch that waits is held in full.

How do you find out whether the GPU waits in a real training? Replace the loader by one that gives the same batch again and again. If the training is faster then, the data were the brake. If it is not, more workers will not help.

## Afterwards

<details>
<summary>How many workers does a loader need?</summary>

At least the time for loading a batch divided by the time of a step. With fewer, the GPU waits, no matter how many batches are loaded ahead.

</details>

<details>
<summary>What does it help to load batches ahead, if there are enough workers?</summary>

It bridges the exceptions. While one slow batch is loading, the GPU lives on the stock.

</details>

<details>
<summary>How do you test whether the data are what slows a training down?</summary>

Feed the same batch again and again, without loading anything. If the steps are much faster then, it was the data.

</details>
