---
name: txf-modern-encoder-decoder-arrangements
title: "One block, three kinds of model"
tags: [transformers, attention, llm]
difficulty: Beginner
---

## Statement

BERT reads a text, GPT writes one, and some models read a picture or a question first and then write. They look like three designs. All of them can be built from the same [block](txf-block-assemble-full-block), and what tells them apart is the mask: who may look at whom.

One mask covers all three. The first `prefix` positions are for reading: they see each other in both directions, and everybody sees them. From there on it is writing: each position sees itself and what came before.

```text
T = 5, prefix = 2        sees  0  1  2  3  4
                        0      x  x  .  .  .
                        1      x  x  .  .  .
                        2      x  x  x  .  .
                        3      x  x  x  x  .
                        4      x  x  x  x  x
```

**The mask.** `prefix_mask(seq_len, prefix)` returns it as an array `(seq_len, seq_len)` to be added to the scores: 0 where a position may look and `-inf` elsewhere.

**The three models.** Each sends `x` of shape `(B, T, d)` through one block and returns the same shape. `block_params` are the weights, as `transformer_block_forward(x, num_heads, mask=…, **block_params)` takes them.

- `encoder_block_forward(x, num_heads, **block_params)`: everybody sees everybody.
- `decoder_block_forward(x, num_heads, **block_params)`: nobody sees the future.
- `prefix_block_forward(x, num_heads, prefix, **block_params)`: the first `prefix` positions read, and the others write.

### Example

The drawing from above, and the two ends: without a prefix the mask is causal, and with a prefix as long as the text it hides nothing.

```python
print(prefix_mask(5, 2))
print(np.isinf(prefix_mask(4, 0)).sum(), np.isinf(prefix_mask(4, 4)).sum())
```

```text output
[[  0.   0. -inf -inf -inf]
 [  0.   0. -inf -inf -inf]
 [  0.   0.   0. -inf -inf]
 [  0.   0.   0.   0. -inf]
 [  0.   0.   0.   0.   0.]]
6 0
```

### Rules

- `prefix` lies between 0 and `seq_len`.
- The mask holds 0 and `-inf` and no `nan`.
- A position of the prefix sees nothing of what is written after it.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: two reasons to be allowed</summary>

Position $i$ may look at position $j$ if one of two things is true. What are they? Look at row 0 and at row 4 of the drawing.

</details>

<details>
<summary>Hint 2: start from a mask you know</summary>

The [causal mask](seq-attention-causal-mask) already covers one of the two reasons. "Everybody sees the prefix" is a sentence about columns: which ones are free for all rows?

</details>

<details>
<summary>Hint 3: three lines for three models</summary>

If the mask is right, an encoder and a decoder are the same call with another number. Which prefix does each of them have?

</details>

## Explanation

There are two reasons why position $i$ may look at $j$: $j$ is in the prefix, or $j$ is not later than $i$. The code starts from the causal mask and opens the first columns.

An encoder is a prefix as long as the text, and a decoder has none. So BERT and GPT are the two ends of one scale. Models that answer questions about pictures often stand in between: the picture and the question are the prefix, and only the answer is written from left to right.

The rows of the prefix do not see the rest, and that has a use. The prefix can be computed once, before the first word is written, and its keys and values stay as they are.

The first transformer, built for translation, took two stacks of blocks, one that reads and one that writes, and joined them with [cross-attention](lm-cross-attention). Most language models today have a single stack that only writes.

## Afterwards

<details>
<summary>What is the difference between the block of BERT and that of GPT?</summary>

The mask. In BERT every position sees all others, in GPT only itself and those before it. The computation is the same.

</details>

<details>
<summary>What is a prefix mask good for?</summary>

For models that first read something that is complete, such as a question or a picture, and then write. The first part sees itself in both directions, and the answer is causal.

</details>
