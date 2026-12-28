---
name: inf-kv-cache-size-estimation
title: "How many requests fit into the memory?"
tags: [inference, kv-cache, memory]
difficulty: Beginner
---

## Statement

The weights of a model take the same room on the GPU all day. What limits how many people it can serve at once is the [KV cache](inf-kv-autoregressive-cache): two vectors for every word, in every layer, for every key-value head, and all of that for each request. With grouped queries, there are fewer key-value heads than query heads, and the cache shrinks with them.

- `kv_cache_bytes(layers, kv_heads, head_dim, seq_len, batch, itemsize)` returns the size of the cache in bytes. `itemsize` is the number of bytes per number, 2 for `float16`.
- `max_batch(free_bytes, layers, kv_heads, head_dim, seq_len, itemsize)` returns how many requests of `seq_len` words fit into the free memory.
- `max_seq_len(free_bytes, layers, kv_heads, head_dim, batch, itemsize)` returns how long the texts can be for `batch` requests.

### Example

A model with 32 layers, 32 heads of 128 numbers each, and 40 GiB left after the weights. With 8 key-value heads in place of 32, four times as many requests fit.

```python
GIB = 1024**3
print(kv_cache_bytes(32, 32, 128, seq_len=1, batch=1, itemsize=2))
print(kv_cache_bytes(32, 32, 128, 8192, 1, 2) / GIB)
for kv_heads in (32, 8):
    print(kv_heads, max_batch(40 * GIB, 32, kv_heads, 128, 8192, 2),
          max_seq_len(40 * GIB, 32, kv_heads, 128, 1, 2))
```

```text output
524288
4.0
32 10 81920
8 40 327680
```

### Rules

- All three functions return an exact `int`. The numbers of large clusters are beyond what a `float` can hold exactly.
- A request that fits only in part does not fit.

### Hints

<details>
<summary>Hint 1: count for one word</summary>

One word in one layer: how many vectors are stored, how many heads does each have, and how long is a head?

</details>

<details>
<summary>Hint 2: ask the first function</summary>

You know the size for any batch. What does one request take? How many of them go into the free memory?

</details>

## Explanation

The size is one product. It is linear in all its factors, which is why the two questions need no formula of their own: one divides the memory by the size of one request, or of one word for all requests. `//` does both the division and the rounding down, and stays exact for any size. `int(free / size)` goes through a `float` and can be off by one for large numbers.

A number worth keeping: 512 KiB per word for a model with 32 layers and a width of 4096 in `float16`. A text of 8192 words then takes 4 GiB, nearly a third of what 7 billion weights take.

In real life a little more is needed. Memory comes in [blocks](inf-kv-paged-attention), of which the last one is not full, and the layers need room for intermediate results. vLLM asks for `gpu_memory_utilization`, takes that share, subtracts weights and peak use, and gives the rest to the cache.

What makes the cache smaller: fewer key-value heads, a [window](txf-modern-sliding-window-attention), [latent vectors](inf-attn-multi-head-latent), or numbers in 8 bits.

## Afterwards

<details>
<summary>From which factors does the size of the KV cache follow?</summary>

2 · layers · key-value heads · head size · words · requests · bytes per number.

</details>

<details>
<summary>What do 8 key-value heads in place of 32 bring?</summary>

A cache of a quarter of the size, so four times as many requests or words in the same memory.

</details>
