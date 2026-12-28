---
name: systems-distributed-tensor-parallel-matmul
title: Every card takes some of the heads
tags: [distributed, attention, transformers]
difficulty: Advanced
---

## Statement

A block of a large transformer is spread over several cards. For the feed-forward part, that works with [columns, then rows, and a single exchange](research-megatron-row-allreduce). Attention can do the same, and it is even more natural: the heads work without knowing of each other. So each card takes some of them. It needs only the parts of the matrices that belong to its heads, and the cards talk once, at the end.

With $H$ heads of the width $w$ and $P$ cards, where $H$ can be divided by $P$:

| matrix | whole | on each card |
| --- | --- | --- |
| `W_Q`, `W_K`, `W_V` | $(d, H w)$, columns in the order of the heads | the columns of its heads, $(d, \frac{H}{P} w)$ |
| `W_O` | $(H w, d)$ | the rows of its heads, $(\frac{H}{P} w, d)$ |

- `share_out(weights, P)` takes the dict of the four matrices and returns a list with one dict for each card.
- `on_one_card(x, part, w)` is what a card computes alone: causal attention with its heads for the text $x$, $(T, d)$, the results of its heads side by side, times its rows of `W_O`. The result has the shape $(T, d)$, and it is *not* the answer yet.
- `parallel_attention(x, weights, w, P)` shares out the matrices, lets every card compute, and adds up. The result has to be the same as with one card.
- `numbers_sent(T, d, H, w, early)` compares two plans for the exchange. If the cards add up at the end, each has $T d$ numbers to give. If they put the heads together *before* `W_O`, `early`, the whole array has $T H w$ numbers. Return the number for the plan.

### Example

```python
rng = np.random.default_rng(0)
T, d, H, w = 5, 12, 6, 4
weights = {name: rng.normal(size=(d, H * w)) for name in ("W_Q", "W_K", "W_V")}
weights["W_O"] = rng.normal(size=(H * w, d))
x = rng.normal(size=(T, d))
one = parallel_attention(x, weights, w, P=1)
for P in (2, 3, 6):
    print(P, np.allclose(parallel_attention(x, weights, w, P), one),
          share_out(weights, P)[0]["W_O"].shape)
print(numbers_sent(T, d, H, w, early=False), numbers_sent(T, d, H, w, early=True))
```

```text output
2 True (12, 12)
3 True (8, 12)
6 True (4, 12)
60 120
```

### Rules

- The scores are divided by $\sqrt w$, and no word sees a later one.
- The number of heads on a card follows from the shape of its matrices and $w$.
- Scores can be 1,000 apart without an overflow.
- `x` and `weights` are not changed.

### Hints

<details>
<summary>Hint 1: heads as an axis</summary>

A card with $h$ heads gets queries of the shape $(T, h w)$. As $(T, h, w)$, with the first two axes swapped, every head has a table of its own, and `@` treats them all at once.

</details>

<details>
<summary>Hint 2: why the parts add up</summary>

The results of all heads side by side, times `W_O`, are a sum: each head times its own rows of `W_O`. It does not matter in which groups the terms are added.

</details>

## Theory

### One exchange for each half of a block

Written out, with $Z_h$ as the result of head $h$ and $O_h$ as its rows of `W_O`:

$$\big[\,Z_0 \mid Z_1 \mid \dots\,\big]\, W_O = \sum_h Z_h\, O_h$$

Every card computes its part of this sum without asking anyone. Then an [all-reduce](systems-distributed-collective-communication-primitives) of $T d$ numbers gives everyone the whole result, and the next half of the block can begin. Together with the feed-forward part, that is two exchanges for each block.

This is what limits the method. The cards wait for each other twice in every block, so it needs very fast connections. One uses it within a machine, and other ways between machines.

### What happens to shared keys

If several heads [share a key](seq-attention-grouped-query-attention), the cut has to go between the groups. With 8 groups, at most 8 cards can take part, or some keys have to be stored twice. The number of cards on which a model will run is one of the reasons for its number of heads.

## Explanation

Every card needs the whole text $x$, but only its part of the matrices. So the weights are shared, and the words are not. The other way around, with all weights on every card and different texts, is the usual [data parallelism](systems-distributed-data-parallelism-gradient-averaging).

The result of a single card looks like an answer: it has the right shape and reasonable numbers. If the sum at the end is forgotten, the program runs with one part in $P$ of the attention. A comparison with one card shows it, and it should be the first test of every such program.

When the model writes, each card keeps the [cache](inf-kv-autoregressive-cache) of its own heads. It is shared out by itself.

## Afterwards

<details>
<summary>How is attention spread over several cards?</summary>

Each card gets some of the heads: their columns of the three matrices for queries, keys and values, and their rows of the output matrix. At the end, the results are added up.

</details>

<details>
<summary>Why does this need fast connections between the cards?</summary>

They have to add up their results once after attention and once after the feed-forward part, in every block, and wait for each other each time.

</details>
