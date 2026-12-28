---
name: dist-communication-overlap
title: Sending gradients while computing the next
tags: [distributed, training, scheduling]
difficulty: Intermediate
---

## Statement

The backward pass goes through the layers from the last to the first, and the gradient of a layer is finished long before the pass is. So one can send it to the other GPUs while the next layer is being computed. But every all-reduce has a fixed delay, no matter how small it is. Frameworks therefore collect gradients in a *bucket* and send it as a whole once it is full.

Follow one step. The layers are given in the order in which the backward pass reaches them.

- Layer $i$ takes `compute[i]` seconds, one layer after the other without a pause, and leaves a gradient of `sizes[i]` bytes.
- As soon as a gradient is finished, it goes into the bucket. If the bucket now holds `bucket` bytes or more, it is full, and the next gradient begins a new one. After the last layer, what is left goes out as well, full or not.
- A bucket with $s$ bytes needs the network for $\text{latency} + s / \text{bandwidth}$ seconds. Only one bucket can be on its way at a time. If the network is still busy, the next bucket waits, in order.

Write two functions.

- `finish_time(compute, sizes, bucket, latency, bandwidth)` returns the time in seconds from the start of the backward pass until the last bucket has arrived.
- `best_bucket(compute, sizes, buckets, latency, bandwidth)` returns the one of the sizes in the list `buckets` with which this is earliest.

### Example

Six layers of 1 second with 100 bytes each. Tiny buckets pay the delay six times and pile up, one huge bucket is sent only when everything is computed, and in between it is best.

```python
compute, sizes = [1.0] * 6, [100] * 6
for bucket in (1, 200, 300, 600):
    print(bucket, finish_time(compute, sizes, bucket, 1.0, 200.0))
print(best_bucket(compute, sizes, [1, 200, 300, 600], 1.0, 200.0))
```

```text output
1 10.0
200 8.0
300 8.5
600 10.0
200
```

### Rules

- There is at least one layer. All times and sizes are at least 0, and `bucket`, `bandwidth` and every size in `buckets` are above 0.
- If a layer leaves a gradient of 0 bytes, it goes into the bucket like any other. If nothing at all lies in the bucket after the last layer, or only 0 bytes, nothing is sent.
- If several sizes are equally good, `best_bucket` returns the smallest of them.

### Hints

<details>
<summary>Hint 1: two clocks</summary>

One clock says when the GPU has finished the layers so far, the other when the network is free again. Which of the two decides when a bucket can leave?

</details>

<details>
<summary>Hint 2: one bucket</summary>

It leaves at the later of two moments: when it is full, and when the network is free. Then the second clock moves on by the time of the bucket.

</details>

<details>
<summary>Hint 3: the last bucket</summary>

After the loop, something may still lie in the bucket. And if the network is done before the last layer, the step still ends only with the backward pass.

</details>

## Theory

### What can be hidden and what cannot

If the network keeps up, only the last bucket is still on its way when the backward pass ends. All others were hidden behind the computation. What remains to be seen is

$$\text{latency} + \frac{s_\text{last}}{\text{bandwidth}}$$

so the last bucket should be small. If the network does not keep up, buckets queue, and the end is set by the sum of all transfers. Then the number of buckets counts, because each brings its own delay.

The two wishes pull in opposite directions. Small buckets leave early and have a small tail, large ones pay the delay less often. For a given model and network, one tries sizes, as `best_bucket` does.

## Explanation

The line that matters is `free = max(now, free) + ...`. With `now + ...` alone, several buckets would travel at once. With `free + ...` alone, a bucket could leave before it is full.

At the end it is `max(now, free)` again. If the last layers have no gradients, the network is done before the GPU is.

PyTorch's `DistributedDataParallel` uses buckets of 25 MB by default (`bucket_cap_mb`), with a smaller first one, so that the network has something to do early. It fills them in the reverse order of the layers in the model, in the hope that this is the order in which the backward pass reaches them. For large models on many machines, where the delay of an all-reduce is above a millisecond, larger buckets are often better.

## Afterwards

<details>
<summary>Why can the gradients of most layers be sent without costing any time?</summary>

They are finished while the backward pass still computes the layers before them. The network works beside it.

</details>

<details>
<summary>What is the disadvantage of very small buckets, and what of very large ones?</summary>

With small ones, the fixed delay of an all-reduce is paid many times. Large ones leave late, and the last one is still on its way when the computation has long ended.

</details>
