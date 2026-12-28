---
name: research-gqa-expand-kv
title: How many heads of keys can you afford?
tags: [attention, inference, memory]
difficulty: Intermediate
---

## Statement

Each head of keys and values that a model has of its own makes it a little better, and every conversation more expensive. For each word that it writes, the card has to read the [whole cache](inf-kv-autoregressive-cache), and all caches together have to fit into its memory. So the number of these heads is a compromise, and it is decided before the training begins, with a calculation like this one.

A model has $H$ query heads. The heads for keys and values must divide $H$ evenly, so that all [groups](seq-attention-grouped-query-attention) have the same size. The card serves $B$ conversations at once with up to $T$ tokens each.

- `cache_bytes(kv_heads, layers, head_dim, tokens, itemsize=2)` returns the bytes of the cache for one conversation: a key and a value for each token, head and layer.
- `step_seconds(cache, batch, weights, bandwidth)` returns how long it takes to write one token in each conversation. The card reads the bytes of the weights once, and the caches of all conversations. The arithmetic is never what it waits for here.
- `affordable(heads, layers, head_dim, tokens, batch, weights, memory, bandwidth, limit)` returns the *largest* possible number of heads for keys and values for which the weights and all caches fit into `memory`, and a step takes at most `limit` seconds. If not even one is possible, return `None`.

### Example

A model with 32 heads and 16 GB of weights, on a card with 80 GB. The more people it has to serve, the more heads must share.

```python
shape = dict(heads=32, layers=32, head_dim=128, tokens=8192)
card = dict(weights=16e9, memory=80e9, bandwidth=2e12, limit=0.03)
for batch in (4, 16, 50, 400):
    k = affordable(**shape, batch=batch, **card)
    if k is None:
        print(f"{batch:3} conversations: too many")
        continue
    total = 16e9 + batch * cache_bytes(k, 32, 128, 8192)
    print(f"{batch:3} conversations: {k:2} heads, {total / 1e9:.0f} GB")
```

```text output
  4 conversations: 32 heads, 33 GB
 16 conversations: 16 heads, 50 GB
 50 conversations:  4 heads, 43 GB
400 conversations: too many
```

### Rules

- `cache_bytes` returns an `int`. `step_seconds` returns a float.
- Both limits may be met exactly.

### Hints

<details>
<summary>Hint 1: which numbers are possible</summary>

For 32 heads: 1, 2, 4, 8, 16 and 32. For 12 heads, there are six as well. How do you find out in Python that one number divides another?

</details>

<details>
<summary>Hint 2: from the top</summary>

Fewer heads never take more memory or time. So the first number from above that keeps both limits is the answer.

</details>

## Theory

### Which of the two limits comes first

With $W$ bytes of weights and a cache of $c$ bytes, the memory asks for $W + Bc \le M$, and the time for $W + Bc \le t \cdot w$, with the bandwidth $w$. It is the same sum on the left! So the smaller one of $M$ and $t \cdot w$ decides. In the example, a step of 30 milliseconds lets the card read 60 GB. That is less than its memory of 80 GB, so it is the time that limits.

### What the model loses

Llama 3 has 32 query heads and 8 for keys and values. In the paper that proposed the groups, a model with 8 was nearly as good as one with 32, and clearly better than one with a single head, while it wrote almost as fast as the latter. Most models since then have chosen a number around a quarter.

## Explanation

The cache of a conversation grows with its length, so the limit is a promise for the worst case. In reality, most conversations are short, and a program that gives out memory [in pages](inf-kv-paged-attention) can serve many more than this calculation allows.

The calculation is also done the other way around. With a finished model, the number of heads is fixed, and one asks for the [largest batch](inf-batch-throughput-latency-tradeoff).

Two other ways lead to a smaller cache: [fewer bits](lm-kv-cache-int8) for each number, and [other layers](research-mqa-kv-elems) that look only at the last words. They can be combined with this one, and good models use all three.

## Afterwards

<details>
<summary>Why do large models have fewer heads for keys and values than for queries?</summary>

All keys and values are kept for the whole conversation and read again for every new token. Fewer heads make the cache smaller, so more people can be served, and faster.

</details>

<details>
<summary>What limits the number of conversations on a card that writes one token at a time?</summary>

The memory that all caches need, and the time to read them. Both grow with the same sum, the weights plus all caches.

</details>
