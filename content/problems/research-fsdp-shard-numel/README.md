---
name: research-fsdp-shard-numel
title: Fetch the next layer while this one works
tags: [distributed, scheduling, memory]
difficulty: Intermediate
---

## Statement

When the weights of a model are spread over many GPUs, no GPU has a whole layer. Before it can compute one, it has to *fetch* the missing shards from the others, and after the layer it frees them again. If it waits for each layer, it loses much time. If it fetches everything at the start, the whole model has to fit into its memory. In between, it fetches a little ahead.

Follow the forward pass of one GPU. Layer $i$ takes `fetch[i]` seconds on the network and `compute[i]` seconds on the GPU. There are `slots` places in memory for whole layers.

- The network fetches one layer at a time, in order. It begins with layer $i$ as soon as it is free and a slot is.
- A layer takes its slot from the start of its fetch until its computation ends.
- The GPU computes one layer at a time, in order. It begins with a layer as soon as the layer is there and the one before is done.

Write two functions.

- `forward_seconds(compute, fetch, slots)` returns when the last layer is done, in seconds from the start.
- `fewest_slots(compute, fetch)` returns the smallest number of slots with which the pass is as fast as with a slot for every layer.

### Example

Fetching is faster than computing, so a second slot hides all of it but the first. If one layer takes long to fetch, more slots help: the network gets a head start.

```python
even, uneven = [1.0] * 5, [1.0, 1.0, 1.0, 6.0, 1.0]
for fetch in (even, uneven):
    print([forward_seconds([2.0] * 5, fetch, slots) for slots in range(1, 6)])
    print(fewest_slots([2.0] * 5, fetch))
```

```text output
[15.0, 11.0, 11.0, 11.0, 11.0]
2
[20.0, 15.0, 13.0, 13.0, 13.0]
3
```

### Rules

- There is at least one layer. All times are at least 0, and `slots` is a whole number and at least 1.
- "As fast" means at most `1e-9` seconds slower, because sums of floats are off in their last digits.

### Hints

<details>
<summary>Hint 1: two times for each layer</summary>

For every layer, note when its fetch ends and when its computation ends. Both can be worked out from the times of earlier layers.

</details>

<details>
<summary>Hint 2: when does a slot get free?</summary>

With 3 slots, layer 5 can only be fetched once layers 0, 1 and 2 are done. Of these, layer 2 is the last. Which one is it for layer $i$ and any number of slots?

</details>

<details>
<summary>Hint 3: the maximum of two</summary>

The fetch begins at the later of two moments, and so does the computation. Write down both pairs.

</details>

## Theory

### What two slots can do

With one slot, nothing overlaps, and the times add up. With two, the next layer is fetched while this one is computed. If each fetch is shorter than the computation beside it, the GPU never waits after the first layer, and more slots bring nothing.

If fetching is slower on average, the network is the bottleneck. Then the pass takes about as long as all fetches together, and no number of slots changes that. What more slots can even out are single layers that take long, as a reservoir evens out a dry week.

## Explanation

Two recurrences describe the whole pass, with $F_i$ and $C_i$ for the ends of fetch and computation and $s$ slots:

$$F_i = \max(F_{i-1},\ C_{i-s}) + f_i, \qquad C_i = \max(F_i,\ C_{i-1}) + c_i$$

Terms with a negative index are 0. Each line has two reasons to wait, and the later one counts. This is how one describes nearly every pipeline with a limited buffer.

FSDP fetches one unit ahead and never has more than two on their way. That is one of its main settings, since each further slot costs the memory of a whole layer. In the backward pass, the same is done in the opposite direction, with the finished gradients going out beside it.

The same trick appears under many names. A data loader prepares the next batches, a processor loads the next lines of memory, and [an all-reduce hides behind the backward pass](dist-communication-overlap).

## Afterwards

<details>
<summary>A GPU fetches each layer from the others before computing it. What does it gain by fetching one layer ahead?</summary>

The network works while the GPU computes. If fetching a layer is faster than computing one, only the first fetch is still seen.

</details>

<details>
<summary>When does fetching further ahead bring nothing?</summary>

If two slots already hide every fetch, or if the network is slower than the GPU on average. In the second case, the fetches set the time.

</details>

<details>
<summary>What is the price of fetching further ahead?</summary>

Memory. Every layer that waits takes its whole size on the GPU.

</details>
