---
name: txf-modern-alibi
title: "ALiBi: distance has a price"
tags: [transformers, attention, llm]
difficulty: Intermediate
---

## Statement

Attention does not know which word is near and which is far. Most models tell it by changing the words: they [add a code](research-sinusoidal-positional-encoding) for the position or [rotate](seq-embeddings-rope) queries and keys. ALiBi leaves the words alone and changes the scores. The further back a word lies, the more is taken off its score. Each head has a price of its own, so some heads look close by and others far. BLOOM and MPT were built this way.

For `H` heads, head $h$ (counted from 1) pays $m_h$ for each step of distance:

$$m_h = 2^{-8h/H} \qquad\qquad B_{hij} = -m_h \cdot (i - j)$$

- `compute_alibi_slopes(num_heads)` returns the prices, shape `(H,)`.
- `compute_alibi_bias(seq_len, num_heads)` returns $B$, shape `(H, T, T)`. Row $i$ belongs to the word that looks, column $j$ to the one looked at.
- `alibi_causal_mask(seq_len, num_heads)` returns what is added to the scores of a language model, shape `(H, T, T)`: the bias, and `-inf` for every later word.

`build_causal_mask` from [the causal mask](seq-attention-causal-mask) is there for you.

### Example

Two of eight heads, for a text of 4 words. The first pays 1/2 per step and the last 1/256. If all words fit equally well, the last word divides its attention as in the last two lines: the first head stays near, and the last one looks everywhere.

```python
print(alibi_causal_mask(4, 8)[0])
last_row = np.exp(alibi_causal_mask(4, 8)[:, -1])
weights = last_row / last_row.sum(axis=1, keepdims=True)
print(weights[0].round(3))
print(weights[7].round(3))
```

```text output
[[ 0.  -inf -inf -inf]
 [-0.5  0.  -inf -inf]
 [-1.  -0.5  0.  -inf]
 [-1.5 -1.  -0.5  0. ]]
[0.102 0.167 0.276 0.455]
[0.249 0.25  0.25  0.251]
```

### Rules

- The bias on its own hides nothing. For later words the distance is negative and the bias positive. Only the mask keeps the future out.
- `num_heads` may be any number from 1 on, and the formula stays the same.

### Hints

<details>
<summary>Hint 1: check the first head</summary>

For 8 heads the prices are 1/2, 1/4, and so on to 1/256. Which exponents of 2 are these, and does your first one belong to $h = 0$ or to $h = 1$?

</details>

<details>
<summary>Hint 2: one table of distances</summary>

The distance $i - j$ is the same for all heads. Build it once, as a table `(T, T)`. The only thing that differs between heads is one factor.

</details>

<details>
<summary>Hint 3: a factor for each table</summary>

The slopes have the shape `(H,)` and the table has `(T, T)`. Which shape do the slopes need so that broadcasting gives `(H, T, T)`?

</details>

## Theory

### What a price does to a weight

The softmax takes the exponential of each score, and there a sum turns into a product:

$$e^{z_j - m\,(i - j)} = e^{z_j} \cdot e^{-m\,(i-j)}$$

So each word keeps its weight from the content, multiplied by a factor that shrinks with the distance. It halves every $\ln 2 / m$ words: every 1.4 words in the first of 8 heads, every 177 in the last. A distant word can still win, if its content fits well enough.

## Explanation

The table of distances is computed once, and `slopes[:, None, None]` multiplies it for each head. The bias has the size of the scores, so it can go wherever a mask goes, and attention itself stays as it is.

The prices are fixed and not learned. The authors tried to learn them as well, and that did not carry over to longer texts.

Nothing in this has a longest length: the table for a longer text is the same table, continued. A model can be run on longer texts than it was trained on, within limits. In a head with a steep price this changes little, because it does not see far anyway.

For numbers of heads that are not a power of 2, the original program does it differently. It takes the prices for the next smaller power of 2 and fills up with every second price of the next larger one. The formula here is the plain one.

## Afterwards

<details>
<summary>What does ALiBi change, and what does it leave alone?</summary>

It takes a price off the scores, distance times a fixed slope of the head. Words, queries, keys and values carry no position at all.

</details>

<details>
<summary>Why does each head get another slope?</summary>

So that some heads stay near and others see far. With one slope for all, every head would have the same range.

</details>
