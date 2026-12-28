---
name: research-goyal-worker-count
title: 256 machines, and one order for all of them
tags: [distributed, large-batches, data]
difficulty: Intermediate
---

## Statement

A batch of 8,192 pictures does not fit on one GPU. So the batch is divided: with 32 pictures for each, 256 workers compute their part of the gradient, and the parts are averaged. The result is to be the same as if one huge machine had done it all.

For this, the workers must agree on who takes which pictures. If each one shuffled the data for itself, some pictures would come up several times in an epoch, and others never. The paper that trained ImageNet in an hour names this as one of the traps, and its rule: *one* shuffle for all, divided among them. Nobody has to send it around. All workers draw it themselves, from the same seed.

- `workers_needed(batch, per_worker)` returns how many workers it takes, if each has room for `per_worker` examples.
- `worker_batches(n, batch, per_worker, worker, epoch, seed)` returns what the worker with the number `worker` (from 0 on) reads in this epoch, as a list with one array of row numbers for each step.

The order of an epoch is `np.random.default_rng([seed, epoch]).permutation(n)`. Step $s$ gets the next `batch` rows of it. What is left at the end and does not fill a batch is dropped. Within the batch of a step, worker 0 takes the first `per_worker` rows, worker 1 the next ones, and so on. The last worker may get fewer.

### Example

Three workers, with a batch of 8 and room for 3 each. Then: how many of 50,000 pictures are seen in an epoch by 256 workers, with one shuffle, and if each worker shuffles with a seed of its own? An epoch has 6 whole batches here, 49,152 pictures.

```python
for worker in range(workers_needed(8, 3)):
    print(worker, *worker_batches(20, 8, 3, worker, epoch=0, seed=0))

count = workers_needed(8192, 32)
for seeds in ([0] * count, range(count)):
    seen = set()
    for worker, seed in enumerate(seeds):
        for rows in worker_batches(50_000, 8192, 32, worker, 0, seed):
            seen.update(rows.tolist())
    print(count, "workers see", len(seen), "pictures")
```

```text output
0 [ 4 19  6] [10  8  0]
1 [ 2 13 16] [12  7  5]
2 [ 3 11] [18 17]
256 workers see 49152 pictures
256 workers see 31259 pictures
```

### Rules

- `workers_needed` rounds up and returns an `int`.
- `worker` is always one of the workers that are needed.
- If `n` is smaller than `batch`, the list is empty.
- Everything depends only on the arguments. A worker needs nothing from the others.

### Hints

<details>
<summary>Hint 1: rounding up</summary>

`batch / per_worker`, rounded up, is $\lceil b / p \rceil$. In whole numbers it also works without a division of floats: `-(-b // p)`.

</details>

<details>
<summary>Hint 2: two slices</summary>

First cut the rows of step $s$ out of the order. Then cut the part of the worker out of these. What does a slice do if its end lies behind the end of the array?

</details>

## Theory

### How much is missed with separate shuffles?

Let $k$ workers each draw their own $n / k$ of all $n$ rows. A given row is missed by one worker with the probability $1 - 1/k$, and by all with

$$\left( 1 - \frac1k \right)^k \approx \frac1e = 37\%$$

So more than a third of the data is not seen in an epoch, for any large number of workers. Other rows come up twice or three times. The training still works, and is a bit worse. Nothing in the log says why.

### Which batch size is it, after all?

The number that decides about the noise of a step and about [the learning rate](research-goyal-scaled-lr) is the whole batch, 8,192. The 32 per worker only say how the work is shared. If the work goes to 128 workers with 64 pictures each, every step stays the same. With this page's order, it even reads the same pictures.

One thing is not the same: [batch norm](dl-training-batchnorm) looks at the pictures of one worker alone. That is why the paper kept 32 per worker in all experiments and changed only the number of workers.

## Explanation

The seed and the number of the epoch together make the order. With the seed alone, [every epoch would have the same one](dl-training-dataset-dataloader). With a random seed for each worker, there is no common order at all. In PyTorch, `DistributedSampler` does this job. It gives worker $r$ the rows $r,\, r + k,\, r + 2k, \dots$ of the order and wants to be told the epoch.

If the last worker has fewer rows, [the mean of the means is not the mean](systems-distributed-data-parallelism-gradient-averaging). One adds up the sums of all workers and divides by the whole batch. Most programs avoid the case and demand that the division has no remainder.

Losing the last rows of an epoch does no harm in training, since the next epoch has another order and drops others. For a measurement on test data, all rows must be counted, and none twice.

## Afterwards

<details>
<summary>Why must all workers of a training use the same shuffled order?</summary>

Only then do their parts fit together: each row is read once per epoch. With separate orders, more than a third of the rows is missed, and others come up several times.

</details>

<details>
<summary>How do 256 workers get the same order without sending it to each other?</summary>

Each draws it from the same seed and the number of the epoch.

</details>

<details>
<summary>A batch of 8,192 is computed by 128 workers in place of 256. What changes for the learning rate?</summary>

Nothing. It goes by the whole batch, and not by the part of a single worker.

</details>
