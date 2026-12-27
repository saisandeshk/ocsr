---
name: inf-kv-paged-attention
title: "Paged attention: memory in blocks, on demand"
tags: [inference, kv-cache, memory, serving]
difficulty: Advanced
---

## Statement

Nobody knows how long an answer will be. A server that reserves room for the longest possible one wastes most of its memory. Paged attention, the idea behind vLLM, cuts the memory for the [KV cache](inf-kv-autoregressive-cache) into blocks of `block_size` words. A request gets a block when it needs one, and a table notes which blocks belong to it, in the order of the text. The blocks can lie anywhere.

The table makes something else possible. If one prompt gets two answers, both can use the same blocks for what they share. Such a block has two owners. Only when one of them wants to write into it does it need a copy of its own.

```text
fork a → b        block 0: 4 of 4 words    owners a, b
                  block 1: 2 of 4 words    owners a, b

append b          b must not write into block 1, a uses it.
                  Copy it to block 2 and write there.

                  a: [0, 1]     b: [0, 2]
```

Write `paged_attention_allocate(block_size, total_blocks, events)`. Blocks have the numbers 0 to `total_blocks - 1`, all free at the start. The events are handled in order:

- `("append", name)` adds one word to a sequence. An unknown name starts a new one.
- `("fork", (name, new_name))` creates a second sequence with the same content. It takes no new block.
- `("free", name)` ends a sequence. Unknown names are ignored.

It returns a dict:

- `"block_tables"`: for every living sequence the list of its blocks,
- `"free_blocks_remaining"`: how many blocks belong to nobody,
- `"out_of_memory_at_event"`: the index of the first event that needed a block when none was free, or `None`. Handling stops there, and that event changes nothing.

### Example

The drawing as events. In the second run `a` ends: block 1 is free again, and block 0 still has an owner. The third run has 2 blocks, and the copy finds no room.

```python
events = [("append", "a")] * 6 + [("fork", ("a", "b")), ("append", "b")]
for blocks, more in ((5, []), (5, [("free", "a")]), (2, [])):
    found = paged_attention_allocate(4, blocks, events + more)
    print(*found.values())
```

```text output
{'a': [0, 1], 'b': [0, 2]} 2 None
{'b': [0, 2]} 3 None
{'a': [0, 1], 'b': [0, 1]} 0 7
```

### Rules

- A new block is taken only when a word has no room, and it is always the free one with the lowest number.
- A block is free again when its last owner is gone.
- An append into a block that others own too takes a new block for the copy, and gives up its share of the old one. A full block is never written to, so it is never copied.

### Hints

<details>
<summary>Hint 1: when a word has no room</summary>

A sequence has `n` words. For which `n` does the next word need a new block, also at the very beginning?

</details>

<details>
<summary>Hint 2: count the owners</summary>

For each block, you need one number that says how many tables it is in. Which of the three events change it, and in which direction? When is a block free?

</details>

<details>
<summary>Hint 3: append has three cases</summary>

The last block is full or missing, or it has room and one owner, or it has room and several. In two of the cases you take a block. Do all checks before you change anything.

</details>

## Explanation

Everything hangs on the owner count. A block is taken with one owner, a fork adds one to every block in the table, and leaving takes one away. At 0 the block goes back to the free ones. This is reference counting, as in Python's own memory, and copying only when somebody writes is what an operating system does when a process forks.

A full block needs no copy, although it is shared, because the next word goes into a new block in any case. So two answers to one long prompt share all of it, except for at most one block.

The free blocks are kept in a heap, which gives the lowest number quickly. For the correctness any free block would do. The memory lost to a sequence is what is empty in its last block, at most `block_size - 1` words. vLLM uses 16 words per block by default and reports less than 4% waste, where earlier servers lost more than half.

Running out of memory is normal in operation. vLLM then stops the youngest request, gives its blocks to the others, and computes it again later.

The price of blocks is paid in attention: keys do not lie in one piece any more, and the kernel has to look up each block in the table.

## Afterwards

<details>
<summary>When does a sequence take a new block?</summary>

When its number of words is a multiple of the block size, or when it has to write into a block that others own as well.

</details>

<details>
<summary>How can several answers to one prompt share its cache?</summary>

Their tables point to the same blocks, and each block counts its owners. Only a block that somebody writes into is copied first.

</details>

<details>
<summary>How much memory does a sequence waste with blocks of 16 words?</summary>

At most 15 words, in its last block. Reserving for the longest answer can waste thousands.

</details>
