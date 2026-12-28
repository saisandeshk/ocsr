---
name: inf-kv-memory-footprint
title: Keep it, or compute it again?
tags: [inference, kv-cache, cost]
difficulty: Intermediate
---

## Statement

Somebody talks with a model for an hour, and then goes for a coffee. The [keys and values](inf-kv-autoregressive-cache) of the whole conversation are still on the graphics card. Should they stay there? They take up room that other people need. But if they are thrown away, the whole conversation has to be computed again when the person comes back. There is also a middle way: move them to slower and cheaper memory, and copy them back later.

All costs can be compared in one unit, *seconds of the card*. A card holds `memory` bytes. Whoever occupies a hundredth of it for 100 seconds has used up one second of the card. Whoever lets it compute for a second as well.

- `bytes_per_token(layers, kv_heads, head_dim, itemsize)` returns the size of the keys and values of one token, in all layers.
- `cost(way, tokens, pause, size, memory, speed)` returns what a pause of `pause` seconds costs for a conversation of so many tokens, each with `size` bytes, in seconds of the card. `speed` is the number of tokens for which the card computes keys and values in a second. A *way* is a dict:
  - `{"name": "again"}`: throw them away and compute all tokens again.
  - `{"name": ..., "price": p, "bandwidth": w}`: keep them in a memory of which a byte costs $p$ times as much as one on the card, and copy them back with $w$ bytes per second. The card waits for the copying. On the card itself, $p = 1$ and $w = \infty$.
- `cheapest(ways, tokens, pause, size, memory, speed)` returns the name of the cheapest way, the first one if several cost the same.

### Example

A conversation of 20,000 tokens with a model of 8 billion weights, on a card with 80 GB. After how long a pause does which way pay off?

```python
size = bytes_per_token(layers=32, kv_heads=8, head_dim=128, itemsize=2)
ways = [
    {"name": "card", "price": 1.0, "bandwidth": float("inf")},
    {"name": "main memory", "price": 0.02, "bandwidth": 25e9},
    {"name": "disk", "price": 0.0005, "bandwidth": 5e9},
    {"name": "again"},
]
print(size)
for pause in (1, 60, 3600, 86_400, 864_000):
    best = cheapest(ways, 20_000, pause, size, memory=80e9, speed=10_000)
    print(f"{pause:7} s  {best}")
```

```text output
131072
      1 s  card
     60 s  main memory
   3600 s  disk
  86400 s  disk
 864000 s  again
```

### Rules

- `bytes_per_token` returns an `int`, the costs are floats.
- `ways` has at least one entry and is not changed.

### Hints

<details>
<summary>Hint 1: what a pause occupies</summary>

The conversation takes `tokens` times `size` bytes. Which share of the card is that? For how many seconds?

</details>

<details>
<summary>Hint 2: two parts for each memory</summary>

A slower memory costs its rent during the pause, and the time for copying at the end. For the card, the second part is 0, since a number divided by infinity is 0.

</details>

## Theory

### The length of the conversation does not matter

Compare "keep it on the card" with "compute it again". For $n$ tokens of $b$ bytes, on a card with $M$ bytes that computes $v$ tokens per second, both cost the same if

$$\frac{n b}{M} \cdot t = \frac{n}{v} \quad\Longrightarrow\quad t = \frac{M}{b\, v}$$

The number of tokens is gone. A long conversation takes more room, and it would also take longer to compute again. In the example, $t$ is about 60 seconds: after a minute, a cache on the card has cost as much as it is worth.

### Why it is worth moving

Main memory costs a fiftieth, so the same calculation gives most of an hour, minus the time for copying. A disk extends it to more than a day. That is why some services keep the beginning of a conversation for five minutes, and offer an hour for a higher price. You can now guess where they keep it.

## Explanation

The calculation charges for what the card *could* have done in the meantime. If nobody else is waiting, an empty card costs the same as a full one, and nothing should be thrown away. In practice, one keeps everything as long as there is room, and lets go of what was [not used for the longest time](production-inference-simulate-prefix-cache-lru).

Models with fewer heads for keys and values have a smaller $b$, and so a longer $t$. A model with 32 heads in place of 8 would have to give up after 15 seconds.

Copying need not be all waiting. A good program begins to copy when the person starts to type.

## Afterwards

<details>
<summary>How long is it worth keeping the keys and values of a conversation on the card, and does it depend on its length?</summary>

Until the room that it takes has cost as much as computing it again. The length does not matter, since both costs grow with it.

</details>

<details>
<summary>What is gained by moving a cache to main memory during a pause?</summary>

A byte there costs a small part of one on the card, so one can afford to keep it much longer. The price is the time for copying it back.

</details>
