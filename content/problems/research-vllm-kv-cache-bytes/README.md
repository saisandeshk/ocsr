---
name: research-vllm-kv-cache-bytes
title: How long can a conversation get?
tags: [inference, kv-cache, memory, papers]
difficulty: Beginner
---

## Statement

While a model writes, it keeps a *key* and a *value* for every token so far, in every layer and for every head. Without this cache, it would have to compute the whole text again for each new token. With it, the memory of the GPU fills up as the conversation goes on. For one conversation, the cache takes

$$2 \cdot \text{layers} \cdot \text{heads} \cdot d \cdot \text{tokens} \cdot \text{bytes per number}$$

where the 2 stands for key and value, and $d$ is the length of the key of one head. `heads` are the heads that have keys and values of their own. If [several share one set](inf-attn-multi-query), it counts once.

Write two functions.

- `kv_cache_bytes(layers, heads, d, seq, nbytes)` returns the bytes for one conversation with `seq` tokens.
- `longest_context(memory, batch, layers, heads, d, nbytes)` returns how many tokens each of `batch` conversations of equal length can have, if `memory` bytes are free for all of their caches.

### Example

Two models with 32 layers and 32 heads of 128 numbers, in 16 bits. In the second one, four heads share one set of keys and values. With 10 GiB of room for 8 conversations, it can remember four times as much.

```python
print(kv_cache_bytes(32, 32, 128, 1, 2), "bytes for each token")
for heads in (32, 8):
    print(heads, longest_context(10 * 2**30, 8, 32, heads, 128, 2))
```

```text output
524288 bytes for each token
32 2560
8 10240
```

### Rules

- All arguments are whole numbers. `seq` can be 0, and the others are at least 1.
- Both results are whole numbers. `longest_context` is rounded down, and is 0 if not even one token has room.

### Hints

<details>
<summary>Hint 1: one token first</summary>

How many bytes does a single token take? The first function knows it already.

</details>

## Theory

### Half a megabyte for a word

The first model of the example has 7 billion weights, or 14 GB. Each token of a conversation adds 512 KiB, more than a hundred thousand times what the token itself takes as a number. A text of 28,000 tokens needs as much memory as the whole model.

This is why the number of people that a GPU can serve is decided less by its arithmetic than by what is left after the weights are loaded.

### Four ways to make it smaller

Each factor of the formula has its own trick. Fewer sets of keys and values: heads share them. A smaller $d$: some models store a short summary of keys and values, and rebuild them from it. Fewer bytes for a number: [the cache in 8 bits](lm-kv-cache-int8). Fewer tokens: old ones are thrown out. Nobody has a trick for the layers that is in wide use, although some models let neighboring layers share.

## Explanation

`//` rounds down, which is right here: a token that has only part of its room has none.

The vLLM paper (Kwon and others, 2023) works out an example. For OPT with 13 billion weights, 40 layers and 5,120 numbers in each, one token takes 800 KB in 16 bits, and a text of 2,048 tokens takes 1.6 GB. Real conversations do not all have the same length, and nobody knows in advance how long they will get. What this does to the memory is [the question of that paper](research-vllm-num-blocks).

If the model itself is spread over several GPUs, so is the cache: each GPU keeps the keys and values of its own heads or layers.

## Afterwards

<details>
<summary>On which numbers does the size of the cache of keys and values depend?</summary>

On the layers, the heads that have keys and values of their own, the length of a key, the tokens, the bytes for a number, and a factor of 2 for key and value.

</details>

<details>
<summary>A model with 32 query heads uses 8 sets of keys and values instead of 32. What happens to the longest conversation that fits?</summary>

It gets four times longer.

</details>

<details>
<summary>What would a model have to do without this cache?</summary>

Compute the keys and values of the whole text again for every new token.

</details>
