---
name: production-multimodal-atomic-chunking
title: Never cut through a table or a caption (chunks of whole blocks)
tags: [retrieval, documents, multimodal]
difficulty: Beginner
---

## Statement

Before a document can be searched, it is cut into pieces, the *chunks*. A cut after every 500 words is fine for plain text. But a report has tables and captions of pictures, and half a table answers nothing. So one treats each paragraph, each table and each caption as a block that is never split, and fills the chunks with whole blocks.

Write `chunk_with_atomic_blocks(blocks, max_chunk_size)`. `blocks` is a list of pairs `(content, size)` in the order of the document, where `size` is a whole number, for example of words. The function returns the chunks, a list of lists of contents. It goes through the blocks and puts each one into the current chunk as long as the sizes in it add up to at most `max_chunk_size`. If the block does not fit, a new chunk begins with it.

A block that is larger than `max_chunk_size` cannot be made smaller. It gets a chunk of its own.

### Example

A short report, once cut after every 9 words and once with whole blocks.

```python
texts = ["Sales grew again.", "Table 1: North 12, South 15", "The south did best.",
         "Figure 2: a map of the stores", "Next year we open two more."]
words = " ".join(texts).split()
for i in range(0, len(words), 9):
    print("cut:  ", " ".join(words[i : i + 9]))
for chunk in chunk_with_atomic_blocks([(t, len(t.split())) for t in texts], 9):
    print("whole:", " | ".join(chunk))
```

```text output
cut:   Sales grew again. Table 1: North 12, South 15
cut:   The south did best. Figure 2: a map of
cut:   the stores Next year we open two more.
whole: Sales grew again. | Table 1: North 12, South 15
whole: The south did best.
whole: Figure 2: a map of the stores
whole: Next year we open two more.
```

### Rules

- The order of the blocks stays, and no block is lost or repeated.
- No chunk is empty. A document without blocks gives `[]`.
- Sizes are at least 1. `blocks` is not changed.

### Hints

<details>
<summary>Hint 1: what to remember on the way</summary>

The current chunk and its size are enough. When a block does not fit, put the current chunk to the finished ones and start again.

</details>

<details>
<summary>Hint 2: two places where a mistake hides</summary>

A very large block at the beginning must not leave an empty chunk before it. And after the last block, the current chunk is not among the finished ones yet.

</details>

## Theory

### Why filling up is the best you can do

Could one get along with fewer chunks if one left some room now and then? No, as long as the order stays.

Compare your chunks with those of any other way to cut. Claim: after $k$ chunks, yours have used at least as many blocks. For $k = 1$ this is true, since you stop only when the next block does not fit. Suppose it is true for $k$. Then your next chunk starts at the same block as the other one or later. If the other chunk ends with block $j$, then the blocks from your start to $j$ are a part of it, and they fit into yours as well. So you get at least to $j$. The claim holds for $k + 1$ too, and at the end you have at most as many chunks.

## Explanation

In the first output, the figure is torn into two pieces. Someone who asks for the map of the stores gets a chunk with half of its caption, or the wrong one. With whole blocks, each piece can be understood by itself. The price is that the chunks are of different sizes, and some are nearly empty.

For a picture, the block holds text that stands for it: the caption, or a description that a model has written. Beside it, one keeps a link to the picture, so that the answer can show it.

The large block with a chunk of its own needs a second look in practice. A model for embeddings reads only up to some length and silently ignores the rest. A long table is better cut between its rows, with [the header repeated for each part](production-multimodal-table-to-dict).

For plain text without such blocks, one often lets [neighboring chunks overlap](agentic-overlapping-chunking), so that no sentence is lost at a cut.

## Afterwards

<details>
<summary>What happens to a block that is larger than the limit?</summary>

It becomes a chunk of its own, larger than the limit. Splitting it would destroy it, and leaving it out would lose it.

</details>

<details>
<summary>Would sorting the blocks by size give fewer chunks?</summary>

Perhaps. But blocks that stand side by side in the document belong together, and a chunk with a mixture of places is hard to understand. So the order stays.

</details>
