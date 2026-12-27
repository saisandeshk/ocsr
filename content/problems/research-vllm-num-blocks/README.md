---
name: research-vllm-num-blocks
title: Room that is reserved and never used
tags: [inference, kv-cache, memory, papers]
difficulty: Beginner
---

## Statement

A server does not know how long an answer will get. The first systems therefore reserved room for the longest possible one: 2,048 tokens for a conversation that ended after 90. The memory was full, and most of it was empty.

vLLM cuts the memory into *blocks* of, for instance, 16 tokens. A conversation gets a new block only when its last one is full, and the blocks can lie anywhere. So at most the end of one block is wasted for each conversation.

How many more conversations fit? `lengths` lists how many tokens each conversation has in the end, in the order in which they come. The memory has room for `pool` tokens. Take the conversations in this order, and stop at the first that does not fit any more.

Write three functions.

- `vllm_num_blocks(seq_len, block_size)` returns how many blocks a conversation with `seq_len` tokens needs. A block that is only partly used counts as a whole one.
- `fit_reserved(lengths, pool, longest)` returns how many conversations fit if room for `longest` tokens is reserved for each.
- `fit_paged(lengths, pool, block_size)` returns how many fit if each takes only the blocks that it needs. The memory has as many blocks as fit completely into `pool`.

### Example

Room for 4,096 tokens, and conversations of very different lengths. Large blocks waste more than small ones.

```python
lengths = [90, 700, 35, 1200, 410, 60, 15, 820, 300, 2000]
print(fit_reserved(lengths, 4096, 2048))
for block_size in (16, 256, 1024):
    print(block_size, fit_paged(lengths, 4096, block_size))
```

```text output
2
16 9
256 7
1024 3
```

### Rules

- All numbers are whole. Lengths can be 0, and no length is above `longest`. `pool` can be 0, and `block_size` and `longest` are at least 1.
- A conversation of 0 tokens needs no block, but in `fit_reserved` it takes its room like any other.
- "Stop at the first" means that later ones do not count, even if they are short enough.

### Hints

<details>
<summary>Hint 1: rounding up</summary>

`//` rounds down. How can you change the number before the division, so that every rest gives one block more?

</details>

<details>
<summary>Hint 2: in order, until it is full</summary>

Keep count of the blocks that are taken. What do you check before you let the next one in?

</details>

## Theory

### Two kinds of waste

Room that is reserved for tokens that never come is wasted for the whole life of the conversation. The paper on vLLM (Kwon and others, 2023) measured systems of the time: only 20 to 38 percent of the memory for the cache held real tokens.

The second kind lies between the reservations. If they have different sizes, gaps are left that are too small for the next one, although they would be enough together. With blocks of one size, there are no such gaps: any free block is as good as any other.

What is left is the unused end of the last block, on average half a block for each conversation. With blocks of 16 and conversations of a thousand tokens, this is less than 1 percent.

### Why not blocks of one token?

Then nothing would be wasted at all. But every block has an entry in a table and has to be found when the cache is read, and a GPU reads a few long pieces faster than many short ones. In the paper, sizes from 16 to 128 worked best for long conversations, and 16 to 32 for short ones.

## Explanation

`-(-n // b)` and `(n + b - 1) // b` both round up. `math.ceil(n / b)` works for lengths like these.

The gain is not only in memory. More conversations fit into one batch, and [each reading of the weights serves them all](inf-batch-throughput-latency-tradeoff). This is why better bookkeeping made the servers in the paper two to four times faster, without any change to the model.

The simulation knows the final lengths. A real server does not. It lets conversations in as long as there are free blocks, and all of them go on growing. What happens when the last block is gone is [another problem](inf-kv-paged-attention).

## Afterwards

<details>
<summary>How much memory does a cache in blocks waste for each conversation?</summary>

Only the unused end of its last block, so less than one block, and half of one on average.

</details>

<details>
<summary>Why did the first servers for language models use only about a third of their cache?</summary>

They reserved room for the longest possible answer, and most answers were much shorter.

</details>

<details>
<summary>What speaks against very small blocks?</summary>

There are more entries to keep, and the GPU reads many short pieces more slowly than a few long ones.

</details>
