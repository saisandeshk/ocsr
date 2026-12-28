---
name: systems-perf-parameter-counting
title: "124,439,808"
tags: [transformers, counting]
difficulty: Intermediate
---

## Statement

That is how many weights the smallest GPT-2 has. Can you find this number with a pencil, to the last digit? Whoever can has understood every matrix in the model. The same function then tells the size of Llama 2 and Llama 3, since all of these models are built from the same few parts.

Write `count_weights(config)`. It returns a dict with the number of weights in each part: `"embeddings"`, `"attention"`, `"feed_forward"`, `"norms"` and `"output"`. A config is a dict:

| key | meaning |
| --- | --- |
| `vocab`, `width`, `layers` | tokens in the dictionary, length $d$ of a word's vector, number of blocks |
| `heads`, `kv_heads` | heads for the queries, and heads for keys and values. Each has $d$ / `heads` numbers |
| `hidden` | width of the inner layer in the feed-forward part |
| `places` | rows in a learned table of positions, or 0 |
| `gated` | `True` if the feed-forward part has a third matrix, a gate, from $d$ to `hidden` |
| `bias` | `True` if every matrix in the blocks, and every norm, has a bias |
| `tied` | `True` if the output layer uses the table of the word vectors again |

The parts:

- *Embeddings*: a vector of $d$ numbers for each token, and one for each place.
- *Attention*, in each block: matrices for queries, keys and values, and one that brings the heads back to $d$.
- *Feed-forward*, in each block: a matrix up to `hidden`, one back down, and the gate if there is one.
- *Norms*: two in each block and one at the end. A norm has a factor for each of the $d$ numbers, and with `bias`, also a term to add to each.
- *Output*: one score for each token, from $d$ numbers, without a bias. It costs nothing if it is tied.

A bias is one number for each output of a matrix.

### Example

```python
gpt2 = dict(vocab=50257, width=768, layers=12, heads=12, kv_heads=12)
gpt2 |= dict(hidden=3072, places=1024, gated=False, bias=True, tied=True)
llama2 = dict(vocab=32000, width=4096, layers=32, heads=32, kv_heads=32)
llama2 |= dict(hidden=11008, places=0, gated=True, bias=False, tied=False)
for config in (gpt2, llama2):
    parts = count_weights(config)
    print(f"{sum(parts.values()):,}")
    for name, count in parts.items():
        print(f"    {name:12} {count:13,}")
```

```text output
124,439,808
    embeddings      39,383,808
    attention       28,348,416
    feed_forward    56,669,184
    norms               38,400
    output                   0
6,738,415,616
    embeddings     131,072,000
    attention    2,147,483,648
    feed_forward 4,328,521,728
    norms              266,240
    output         131,072,000
```

### Rules

- All results are whole numbers.
- `config` is not changed.

### Hints

<details>
<summary>Hint 1: a matrix with its bias</summary>

Write a small function for a matrix that turns $a$ numbers into $b$. How many weights does it have, and how many more with a bias? Then every part is a sum of such matrices.

</details>

<details>
<summary>Hint 2: fewer heads for keys and values</summary>

The queries have `heads` times $d$ / `heads` numbers, which is $d$. The keys have `kv_heads` times $d$ / `heads`. The matrix at the end starts from all query heads.

</details>

## Theory

### Where the weights are

In Llama 2 with 7 billion weights, a third is in attention and nearly two thirds in the feed-forward part. The norms do not matter. In the small GPT-2, a third of all weights is in the table of word vectors, because its dictionary is as large as that of a model ten times its size.

Without details, one can remember: a block has about $12 d^2$ weights, four $d^2$ in attention and eight in the feed-forward part. Doubling the width makes a model four times as large, doubling the number of blocks only twice.

### What the config leaves out

The number of heads changes nothing in the count, as long as all have their own keys: more heads are narrower ones. And the longest text that a model can read costs weights only with a learned table of positions. Models that [rotate](seq-embeddings-rope) instead have no such row in the table at all.

## Explanation

A count that is right to the last digit is a test for a program that builds a model. If your GPT-2 has 163,037,184 weights, the output layer is not tied: the difference is precisely one table of word vectors, $50257 \cdot 768$.

For memory, multiply: 2 bytes for each weight in half precision, so 13.5 GB for Llama 2 with 7 billion. Names such as "7B" are rounded generously. This one has 6.74 billion.

In PyTorch, `sum(p.numel() for p in model.parameters())` gives the same. A tied table is counted once there, because it is the same object.

## Afterwards

<details>
<summary>Roughly how many weights does a block of a transformer with vectors of length d have, and where are they?</summary>

About 12 d²: four matrices of d² in attention, and eight d² in the feed-forward part.

</details>

<details>
<summary>What does it mean that the output layer is tied?</summary>

It uses the table of the word vectors again, turned around. That saves one table of vocabulary times width.

</details>
