---
name: research-vllm-block-lookup
title: A row of tokens that lies in pieces
tags: [inference, kv-cache, indexing, papers]
difficulty: Beginner
---

## Statement

The cache of a conversation is stored in *blocks* of $b$ tokens, which lie anywhere in one large array, the *pool*. For each conversation, a *block table* lists the numbers of its blocks in the order of the text. So token $t$ belongs to entry $\lfloor t / b \rfloor$ of the table, and has the place $t \bmod b$ within that block.

Programs do the same with the memory of a computer: each sees one long row, and a table says where the pieces really lie.

```text
block table of a conversation with 7 tokens, b = 3

entry          0          1          2
tokens      0  1  2    3  4  5    6  -  -
block          5          0          2
```

Write two functions.

- `block_table_lookup(block_table, token_idx, block_size)` returns the pair `(block, place)` for a token: the number of its block in the pool, and its place there.
- `read_sequence(pool, block_table, length)` returns the entries of the first `length` tokens in the order of the text, as an array of the shape $(\text{length}, d)$. `pool` has the shape (blocks, $b$, $d$), and $d$ is the length of a key.

### Example

Seven tokens in three blocks. Each key here consists of one number, ten times its block plus its place.

```python
pool = 10 * np.arange(6)[:, None, None] + np.arange(3)[None, :, None]
table = [5, 0, 2]
print([block_table_lookup(table, t, 3) for t in range(7)])
print(read_sequence(pool, table, 7).ravel())
```

```text output
[(5, 0), (5, 1), (5, 2), (0, 0), (0, 1), (0, 2), (2, 0)]
[50 51 52  0  1  2 20]
```

### Rules

- `token_idx` lies within the table. The table can have more entries than `length` needs, and `length` can be 0.
- The tokens that are read are a copy. Neither the pool nor the table is changed.
- Use no loop over the tokens in `read_sequence`.

### Hints

<details>
<summary>Hint 1: entry and place</summary>

Both numbers come from the same division. One is the quotient, and the other one the rest.

</details>

<details>
<summary>Hint 2: many tokens at once</summary>

`pool[blocks, places]` with two arrays of the same length picks one entry for each pair. How do you get these arrays for the tokens $0, 1, \dots, \text{length} - 1$?

</details>

<details>
<summary>Hint 3: or whole blocks</summary>

`pool[block_table]` copies the blocks in the right order. After that, which two axes have to become one, and what is too much at the end?

</details>

## Explanation

Both ways in the hints are right. The second one reads whole blocks, and that is what a GPU likes: a block lies in memory without gaps, and only the jumps between blocks cost something.

For attention, the order of the blocks in the pool does not matter at all. Each query compares itself with every key, and the result is the same as with a cache that lies in one piece. Only the kernel has to know about the table. This is what the paper on vLLM calls *PagedAttention*.

A mistake that is hard to find is to use the entry of the table as if it were the block, `pool[t // b, t % b]`. As long as only one conversation runs and gets the blocks 0, 1, 2 in this order, everything is right.

The table makes more possible than saving room. Two conversations with the same beginning can have [the same blocks in their tables](inf-kv-prefix-cache), so that the beginning is stored once.

## Afterwards

<details>
<summary>Blocks have 16 tokens. Where does token 100 of a conversation lie?</summary>

In the block that entry 6 of its table names, at place 4, since $100 = 6 \cdot 16 + 4$.

</details>

<details>
<summary>Why can the blocks of a conversation lie anywhere in memory?</summary>

The block table says where each piece of the text lies, and the kernel looks there. Nothing else needs them to be neighbors.

</details>
