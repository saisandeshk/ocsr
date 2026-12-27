---
name: inf-kv-prefix-cache
title: "The same beginning is computed only once"
tags: [inference, kv-cache, hashing, serving]
difficulty: Intermediate
---

## Statement

Thousands of requests start with the same instructions, and only the end differs. Their [KV cache](inf-kv-autoregressive-cache) is the same up to the first word that is not. A server keeps the blocks of earlier requests and looks up how much of a new prompt it has already computed.

The key and value of a word depend on all words before it. So a block may only be used again if everything in front of it is equal too. This is why each block gets a hash that contains the hash of the block before it:

$$h_i = \text{SHA-256}(h_{i-1}\,|\,\text{block}_i) \qquad h_{-1} = \text{SEED}$$

- `block_hashes(tokens, block_size)` cuts the token ids into blocks and returns the hash of each full block, as hexadecimal text. A rest at the end that does not fill a block has no hash. The text to be hashed is the previous hash, a `|`, and the ids joined with commas: `SEED|1,2` for a first block of 1 and 2.
- `prefix_cache_lookup(tokens, block_size, cache_store)` compares a prompt with the store, a list of known hashes. It returns a dict:
  - `"blocks_reused"`: how many blocks from the beginning are known without a gap,
  - `"reused_tokens"`: how many words that is,
  - `"tokens_to_prefill"`: the words that still have to be computed,
  - `"updated_cache_store"`: the sorted list of all known hashes, together with those of this prompt.

### Example

The second prompt shares four words with the first, which makes two blocks. The third has the block `[3, 4]` as well, but behind another beginning, and gets nothing.

```python
store = []
for prompt in ([1, 2, 3, 4, 5], [1, 2, 3, 4, 9, 9], [7, 7, 3, 4]):
    found = prefix_cache_lookup(prompt, 2, store)
    store = found["updated_cache_store"]
    print(found["blocks_reused"], found["tokens_to_prefill"], len(store))
print(block_hashes([1, 2, 3, 4, 5], 2)[1][:16])
```

```text output
0 [1, 2, 3, 4, 5] 2
2 [9, 9] 3
0 [7, 7, 3, 4] 5
55a0256ebb37392d
```

### Rules

- The search ends at the first block that is not in the store, whatever comes later.
- The hashes are the same in every run and on every machine.
- `tokens` and `cache_store` stay as they were.

### Hints

<details>
<summary>Hint 1: full blocks only</summary>

How many full blocks do `n` tokens have? Where does the last one end?

</details>

<details>
<summary>Hint 2: carry the hash along</summary>

Which text goes into the hash of block 2, and which part of it do you know from the step before? `hashlib.sha256(data).hexdigest()` takes bytes.

</details>

<details>
<summary>Hint 3: count until the first miss</summary>

You go through the hashes in order. Counting all known ones is not the same as counting until one is missing. `itertools.takewhile` does the second.

</details>

## Explanation

With a hash for each block alone, the third prompt of the example would find `[3, 4]` in the store and use keys and values that were computed behind another text. The answer would be wrong, and only for some requests, depending on who asked before. The chain rules this out: equal hashes mean equal text from the very beginning.

It also makes the search short. If a block is unknown, no later one can be known in a clean store. The rule about the gap matters when old blocks are thrown away, and a later block may have outlived an earlier one.

Python's `hash()` is not used, since for texts it changes with every start of the program. Then a store on disk, or one shared by two servers, would never match. vLLM has the same choice under `prefix-caching-hash-algo`, with SHA-256 as the safe one: with a weak hash, an attacker could look for collisions.

If a prompt is known completely, one thing is still missing: the scores for the next word come from the output of the last one, and that is not in the cache. Servers therefore compute at least the last word again.

What helps you when you write prompts: the fixed part goes to the front. A date or a user name in the first line makes everything after it new.

## Afterwards

<details>
<summary>Why does the hash of a block contain the hash of the block before?</summary>

Keys and values depend on all words before them. A block may only be used again if the whole beginning is equal.

</details>

<details>
<summary>How do you write prompts so that the prefix cache helps?</summary>

What stays the same goes to the front, what changes to the end. The first difference makes all blocks after it new.

</details>
