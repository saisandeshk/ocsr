---
name: research-mqa-kv-elems
title: Not every layer needs the whole text
tags: [kv-cache, attention, memory]
difficulty: Intermediate
---

## Statement

A conversation of 100,000 tokens needs an enormous [cache](inf-kv-cache-size-estimation), if every layer keeps a key and a value for each of them. But most layers look mostly at the last few hundred words. So recent models mix: a few layers see the whole text, and the others a *window* of the last words, and forget the rest. Some layers even do without a cache of their own and use that of an earlier layer.

A model is a list of layers, from the first to the last. A layer is a dict of one of three kinds:

| layer | keeps |
| --- | --- |
| `{"kv_heads": k}` | keys and values of all tokens |
| `{"kv_heads": k, "window": w}` | those of the last $w$ tokens |
| `{"same_as": i}` | nothing, it uses the cache of layer $i$, counted from 0 |

- `cache_bytes(layers, tokens, head_dim, itemsize)` returns the bytes of the whole cache for a conversation with so many tokens.
- `longest_text(layers, memory, head_dim, itemsize)` returns the largest number of tokens for which the cache fits into `memory` bytes. If the cache stops growing at some length and all of it fits, return `math.inf`. If not even one token fits, return 0.

### Example

Twenty-four layers, all alike. Then one in six sees the whole text, and the others a window. Then every second one of those that see the whole text uses the cache of the one before.

```python
whole, window = {"kv_heads": 8}, {"kv_heads": 8, "window": 1024}
plain = [whole] * 24
mixed = [whole if i % 6 == 5 else window for i in range(24)]
shared = [{"same_as": i - 6} if i % 12 == 11 else mixed[i] for i in range(24)]
for layers in (plain, mixed, shared):
    size = cache_bytes(layers, 100_000, head_dim=128, itemsize=2)
    longest = longest_text(layers, 4e9, head_dim=128, itemsize=2)
    print(f"{size / 1e9:5.2f} GB for 100,000 tokens, up to {longest:,} in 4 GB")
```

```text output
 9.83 GB for 100,000 tokens, up to 40,690 in 4 GB
 1.72 GB for 100,000 tokens, up to 239,020 in 4 GB
 0.90 GB for 100,000 tokens, up to 478,041 in 4 GB
```

### Rules

- `same_as` always points to an earlier layer that has a cache of its own.
- A key and a value have `kv_heads` times `head_dim` numbers each.
- The bytes are of type `int`, and so is the longest text unless it is infinite.
- `memory` can be a trillion bytes. Trying all lengths one by one would take too long.

### Hints

<details>
<summary>Hint 1: how many tokens a layer keeps</summary>

A layer with a window keeps all tokens as long as there are fewer than $w$, and $w$ after that. So it is the smaller one of two numbers.

</details>

<details>
<summary>Hint 2: when does it stop growing?</summary>

Once the text is longer than every window, only the layers without one grow. What if there are none? Then compare the cache at the length of the largest window with the memory.

</details>

<details>
<summary>Hint 3: searching a length</summary>

The size never falls when the text gets longer. So double the length until it does not fit, and then halve the gap. Or compute what is left after all windows are full, and divide.

</details>

## Theory

### What a window loses

A layer with a window of 1,024 tokens cannot look further back. But the word that it sees carries something of what was before it, because lower layers have already mixed it in. After 20 layers with windows, news from 20,000 tokens back could in principle arrive. In practice little does, and so every few layers, one sees everything. It fetches what is far away, and the layers after it work with that.

### The size for long texts

With $a$ layers that see all, a cache grows by $a$ times the bytes of a token and layer. In the example, that is 4 of 24 layers, so for long texts the cache is six times as small. Gemma 2 and 3 were built like this, and other models have followed.

## Explanation

The window also makes the work smaller: a layer with a window compares a new word with 1,024 others, however long the text is.

A cache with a window need not move its rows. A new row is written over the oldest one, at the place `position % window`, as in a [ring](txf-modern-sliding-window-attention). Attention does not care about the order of the rows, as long as the positions are in the keys.

Sharing between layers looks daring. The later layer asks its own questions, but gets answers from keys that were made for another one. If the model is trained like this from the start, it costs little.

## Afterwards

<details>
<summary>How do models with a mix of layers keep the cache of a long conversation small?</summary>

Most layers keep only a window of the last tokens. A few see the whole text, and only their part grows with the length.

</details>

<details>
<summary>How can a layer with a window know anything about words that are further back?</summary>

The words in its window carry something of what earlier layers have mixed in, and some layers in between see the whole text.

</details>
