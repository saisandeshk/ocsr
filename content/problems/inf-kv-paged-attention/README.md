---
name: inf-kv-paged-attention
title: Who has to leave when the blocks run out
tags: [inference, kv-cache, serving, simulation]
difficulty: Advanced
---

## Statement

A server keeps the caches of all conversations in blocks of equal size. A conversation takes a new block only [when its last one is full](research-vllm-num-blocks), so nobody has to know how long it will get. But all of them grow, and at some point the last free block is gone in the middle of an answer. Then somebody has to leave. vLLM lets the conversation go that came last: its blocks are freed, and later it is computed again from its text. The one that has waited the longest is never sent away for a newer one.

Write the class `Blocks` for a memory with `total` blocks, numbered from 0, of `block_size` tokens each. Its fields are set up in the starter:

- `tables`: for each conversation in memory, the list of its blocks, in the order of its text. The conversations stand in the order in which they came.
- `lengths`: for each of them, the number of its tokens.
- `free`: the set of the free blocks.

Two methods are yours.

- `append(name)` adds one token to the conversation `name`, which begins with it if it is not in memory. If this needs a new block, take the free one with the *lowest number*. If none is free, send away the conversation that came last, and again, until one is free. This can be the conversation `name` itself: then its token is not stored, and `append` is over. Return the list of the names that were sent away, in the order in which they left.
- `release(name)` ends a conversation. Its blocks are free again.

### Example

Three blocks for two tokens each. When `a` needs its second block, the last one, `c`, has to go.

```python
blocks = Blocks(total=3, block_size=2)
for name in "abcab":
    print(name, blocks.append(name), blocks.tables)
print(blocks.append("a"), blocks.tables, blocks.lengths)
blocks.release("a")
print(blocks.free)
```

```text output
a [] {'a': [0]}
b [] {'a': [0], 'b': [1]}
c [] {'a': [0], 'b': [1], 'c': [2]}
a [] {'a': [0], 'b': [1], 'c': [2]}
b [] {'a': [0], 'b': [1], 'c': [2]}
['c'] {'a': [0, 2], 'b': [1]} {'a': 3, 'b': 2}
{0, 2}
```

### Rules

- Whoever was sent away or released is in none of the fields any more. If it comes again, it begins anew with its first token, and counts as the newest.
- A conversation that is not yet in memory and needs its first block is the newest already. If no block is free, only it itself is sent away, and nobody else.
- `release` is only called for conversations in memory. `total` and `block_size` are at least 1.

### Hints

<details>
<summary>Hint 1: when is a new block needed?</summary>

The first token needs one, and so does the first after each full block. Which condition on the length covers both?

</details>

<details>
<summary>Hint 2: who came last?</summary>

A dictionary in Python keeps the order in which its keys were added. `next(reversed(tables))` is the newest key. What has to be true for a new conversation, so that this finds it as well?

</details>

<details>
<summary>Hint 3: the loop</summary>

As long as no block is free: find the newest, release it, note its name. If it is the one that wanted to grow, stop.

</details>

## Theory

### Why the newest

Somebody's work is lost in any case. The newest conversation has usually written the least, so the least has to be computed again. And if the oldest always stays, it will come to its end at some point and free its blocks. So the server always gets somewhere. If the oldest could be sent away, two long conversations might throw each other out again and again, and neither would ever be done.

### All blocks or none

It would not help to take only one block from a conversation. To write its next token, it needs the keys and values of its whole text. So all its blocks are freed together. The paper on vLLM calls this *all or nothing*.

## Explanation

Entering the new conversation into `tables` before looking for a block makes the special case vanish: it is then the newest, and the loop finds it first.

Forgetting to remove the length of a conversation that was sent away is a mistake that shows late. When it comes back, its first token is counted as its fifth, and it writes into a block that it does not have.

A set with `min` looks at all free blocks each time. That is fine for a simulation. A server with a hundred thousand blocks keeps them in a queue and takes any free one, since the number of a block has no meaning. The lowest one is taken here only so that everybody gets the same result.

Being sent away has a price: the text so far has to be computed again in one pass. The alternative is to copy the blocks to the memory of the host and back. Which is faster depends on the length of the text and on the connection between the two.

## Afterwards

<details>
<summary>A server lets conversations grow without knowing their lengths. What does it do when no block is free?</summary>

It sends away the conversation that came last, frees all of its blocks, and computes it again later from its text.

</details>

<details>
<summary>Why is the oldest conversation never sent away?</summary>

It can then always finish and free its blocks. Otherwise conversations could throw each other out forever.

</details>

<details>
<summary>Why are all blocks of a conversation freed at once?</summary>

The next token needs the keys and values of the whole text. A part of them is of no use.

</details>
