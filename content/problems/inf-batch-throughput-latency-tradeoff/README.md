---
name: inf-batch-throughput-latency-tradeoff
title: What a bigger batch costs in waiting
tags: [inference, serving, kv-cache]
difficulty: Intermediate
---

## Statement

A server writes for many people at once: in each *step*, one token for each of the $B$ conversations in its batch. More conversations share the reading of the weights, so more tokens come out in total. But each conversation brings its own cache of keys and values, which has to be read in every step and has to fit into the memory. So the steps get longer, and at some point there is no room.

How many conversations can the server take? For conversations with `context` tokens in the cache each, a step takes

$$t(B) = \max\left(\frac{\text{weights} + B \cdot \text{cache}}{\text{bytes per second}},\ \frac{B \cdot \text{flop per token}}{\text{flop per second}}\right)$$

where the cache of one conversation has `context` times `cache_bytes_per_token` bytes. A `Gpu` and a `Model` are in the starter.

Write two functions.

- `step_seconds(gpu, model, batch, context)` returns $t(B)$ in seconds.
- `largest_batch(gpu, model, context, limit)` returns the pair `(batch, why)`: the largest batch for which a step takes at most `limit` seconds and the weights and all caches fit into `memory_bytes`, and what stands in the way of one more: `"memory"` if it would not fit, and `"time"` if it would fit but take too long.

### Example

A model with 14 GB of weights on a GPU with 24 GB. Everybody should get at least 40 tokens per second. With short conversations, this wish sets the limit, and with longer ones the memory.

```python
gpu = Gpu(flop_per_second=80e12, bytes_per_second=1e12, memory_bytes=24e9)
model = Model(weight_bytes=14e9, flop_per_token=14e9, cache_bytes_per_token=128e3)
for context in (250, 2000, 8000, 32000):
    batch, why = largest_batch(gpu, model, context, limit=0.025)
    total = batch / step_seconds(gpu, model, batch, context)
    print(context, batch, why, round(total), "tokens per second")
```

```text output
250 142 time 5714 tokens per second
2000 39 memory 1626 tokens per second
8000 9 memory 388 tokens per second
32000 2 memory 90 tokens per second
```

### Rules

- Exactly as much memory as there is, and exactly as much time as is allowed, are both fine.
- If not even one conversation is possible, the batch is 0, and `why` tells what stands in the way of the first.
- `context` and `batch` are at least 1, and all other numbers are above 0.

### Hints

<details>
<summary>Hint 1: try one more</summary>

Start with a batch of 0 and ask whether one more would fit and be fast enough. If not, you know the batch and the reason at the same moment.

</details>

<details>
<summary>Hint 2: which reason?</summary>

One more conversation can break both limits. What does the statement say about this case?

</details>

## Theory

### Two speeds

Each person gets $1 / t(B)$ tokens per second, and the server writes $B / t(B)$ in total. As long as the reading takes longer,

$$\frac{B}{t(B)} = \frac{r \cdot B}{W + B \cdot K}$$

with the bandwidth $r$, the weights $W$ and the cache $K$ of one conversation. For small $B$, this grows in proportion to $B$. For large $B$ it comes near $r / K$ and grows no more: then the time goes into reading the caches, and these are not shared.

The weights and the caches take equal time at $B = W / K$. Up to there, a larger batch makes each person wait less than twice as long and gives the owner a lot. Beyond, both change places.

### Why long conversations are expensive

$K$ grows with the length of the conversation. So with four times the context, about a quarter as many fit, and each of them costs four times as much. This is why so much work goes into making the cache smaller: [shared keys and values](inf-attn-multi-query), [fewer bits](lm-kv-cache-int8), and [no wasted room](research-vllm-num-blocks).

## Explanation

Both conditions only get harder with a larger batch, so the first batch that breaks one is the end. One could also solve each condition for $B$ and take the smaller result. Rounding down a quotient of floats can then be off by one when a limit is met exactly, and the loop is safe from this.

In practice, conversations have different lengths and get longer with each step. A server therefore does not plan with a number of conversations. It counts the blocks of its cache that are still free, and lets a new request in as long as there are enough.

## Afterwards

<details>
<summary>More conversations in a batch: what happens to the tokens per second for each person, and what to those of the whole server?</summary>

Each person gets fewer, and the server writes more in total, up to a limit that the reading of the caches sets.

</details>

<details>
<summary>Which two things limit the number of conversations on a GPU?</summary>

The memory, which has to hold all their caches, and the time of a step, in which all caches have to be read.

</details>
