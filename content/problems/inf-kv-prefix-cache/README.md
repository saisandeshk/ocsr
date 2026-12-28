---
name: inf-kv-prefix-cache
title: The same beginning, computed once
tags: [inference, kv-cache, hashing]
difficulty: Intermediate
---

## Statement

Every request to an assistant begins with the same long instructions, and every turn of a chat repeats all turns before it. The keys and values of a token depend only on this token and on those before it. So if two texts begin alike, this part of the cache is the same, and the second request can use what the first one has computed.

The cache is stored in *blocks* of `block_size` tokens. To find a block again, it needs a key that stands for everything up to its end, and not only for its own tokens: the same words after another beginning have other keys and values. So the key of a block is made from the key of the block before it and its own tokens. The starter brings `digest(before, tokens)` along, which returns a short string for both.

Write two functions.

- `block_keys(tokens, block_size)` returns the list of the keys of all *full* blocks, in order. The first block has `""` as the key before it. Tokens at the end that fill no block have no key.
- `tokens_to_compute(requests, block_size)` takes the requests one after the other, each a list of tokens, and returns for each how many of its tokens have to be computed. The blocks of all earlier requests are known. A request reuses blocks from its beginning up to the first one that is not known. Afterwards, all its full blocks are known too.

At least the last token of a request always has to be computed, because the next token is predicted from it. So the block that contains the last token cannot be reused, even if it is known.

### Example

Blocks of four. The second request has the same first eight tokens. The third one has only its middle in common with the others, and that does not help.

```python
system = [1, 2, 3, 4, 5, 6, 7, 8]
requests = [system + [20, 21], system + [30, 31, 32], [9, 9, 9, 9, 5, 6, 7, 8, 40]]
print(tokens_to_compute(requests, 4))
print(block_keys(system, 4)[1] == block_keys(requests[2], 4)[1])
```

```text output
[10, 3, 9]
False
```

### Rules

- A token is a whole number. Every request has at least one token. `block_keys` also takes an empty list, and returns an empty one.
- Requests are handled one after the other. Later ones can use everything from earlier ones.
- Nothing is ever thrown out of the cache here.

### Hints

<details>
<summary>Hint 1: a chain</summary>

Walk through the blocks and carry the last key along. Where does the last full block begin?

</details>

<details>
<summary>Hint 2: counting from the beginning</summary>

Go through the keys of a request and stop at the first unknown one. Why would it be wrong to count all known keys?

</details>

<details>
<summary>Hint 3: the last token</summary>

A request with 8 tokens and blocks of 4 can reuse one block at most, and with 9 tokens two. How many can it be with $n$ tokens?

</details>

## Theory

### Why a chain

The key of block $k$ contains the key of block $k - 1$, and this one contains the one before. So two blocks have the same key only if everything up to their end is the same. One lookup for each block answers a question about the whole text.

Without the chain, a block with the words "the answer is" would be found after any beginning, and the model would go on with keys and values that belong to another text. It would write something plausible and wrong.

### What it saves

If a share $h$ of all prompt tokens is found, only $1 - h$ of the prefill is left. With instructions of 2,000 tokens and questions of 100, more than 95% is found. The text of the answer does not change, and the first token comes much sooner.

## Explanation

`(n - 1) // block_size` is the largest number of blocks that may be reused, for every $n$. It leaves out the block of the last token without a case of its own.

A real key has to be long enough that two different texts never get the same one. With a short one, or with one that somebody can work out in advance, a user could be given the cache of another person's text. SHA-256, as in `digest`, is safe here. Python's own `hash` is not made for this, and for strings it gives other values in each process.

Servers such as vLLM do the same with their [table of blocks](research-vllm-block-lookup): a known block is entered into the table of the new conversation and not even copied. SGLang keeps the texts in a tree instead, in which common beginnings share a branch. When the memory is full, [some of the blocks have to go](production-inference-simulate-prefix-cache-lru).

To get much out of it, put what is always the same at the beginning of a prompt, and what changes at its end. One date in the first line makes all that follows useless for the cache.

## Afterwards

<details>
<summary>Two prompts have the same paragraph, but different first sentences. Can the second one reuse the cache of the paragraph?</summary>

No. The keys and values of a token depend on everything before it.

</details>

<details>
<summary>What does the key of a cached block have to stand for?</summary>

For all tokens from the beginning of the text up to the end of the block. It is made from the key of the block before and the tokens of this one.

</details>

<details>
<summary>How do you order a prompt so that a prefix cache helps?</summary>

What stays the same comes first, such as instructions and documents. What changes comes last.

</details>
