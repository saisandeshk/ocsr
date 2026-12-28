---
name: inf-prefill-decode-bottleneck
title: Faster arithmetic or faster memory?
tags: [inference, hardware, kv-cache]
difficulty: Intermediate
---

## Statement

A request comes to a server that has nothing else to do. First comes the *prefill*: the model reads the whole prompt in one pass, fills the cache with a key and a value for each token, and gives the first token of the answer. Then comes the *decoding*: one pass for each further token. Which of the two parts takes longer, and what would make it faster?

A pass does two things at the same time, and lasts as long as the slower one.

- **Arithmetic**: `flop_per_token` operations for each token that goes in.
- **Reading**: all weights once, and in the decoding also the cache of all tokens so far.

For a prompt with $P$ tokens and an answer with $A$ tokens, these are:

| pass | tokens that go in | reads |
| --- | --- | --- |
| prefill | $P$ | the weights |
| decoding step $k = 1, \dots, A - 1$ | 1 | the weights, and the cache of $P + k - 1$ tokens |

A `Chip` with `flop_per_second` and `bytes_per_second`, and a `Model` with `weight_bytes`, `flop_per_token` and `cache_bytes_per_token` are in the starter. Write two functions.

- `request_seconds(chip, model, prompt, answer)` returns the pair of the seconds for the prefill and for all steps of the decoding.
- `better_upgrade(chip, model, prompt, answer)` returns `"arithmetic"` if the whole request gets shorter with twice the operations per second than with twice the bytes per second, and `"memory"` otherwise.

### Example

A model with 7 billion weights in 16 bits. With an ordinary chat, nearly all of the time goes into the decoding. If a long document is summarized in one word, it is the other way round.

```python
chip = Chip(flop_per_second=400e12, bytes_per_second=2e12)
model = Model(weight_bytes=14e9, flop_per_token=14e9, cache_bytes_per_token=0.5e6)
for prompt, answer in ((500, 300), (30000, 2)):
    seconds = request_seconds(chip, model, prompt, answer)
    better = better_upgrade(chip, model, prompt, answer)
    print([round(s, 4) for s in seconds], better)
```

```text output
[0.0175, 2.1415] memory
[1.05, 0.0145] arithmetic
```

### Rules

- `prompt` and `answer` are at least 1. An answer of one token needs no decoding, and this part takes 0 seconds.
- If both upgrades are equally good, the answer is `"memory"`.

### Hints

<details>
<summary>Hint 1: one pass</summary>

Both parts consist of passes, and every pass has the same formula. What are its two inputs?

</details>

<details>
<summary>Hint 2: another chip</summary>

`chip._replace(bytes_per_second=...)` returns a new `Chip` with one value changed. What do you have to compare?

</details>

## Theory

### Why the two parts differ so much

A weight that has been read can be used for every token of the pass. In the prefill these are hundreds or thousands, so the arithmetic takes longer than the reading. In the decoding there is one, and the chip waits for its memory.

The border lies where both take the same time. With 2 operations for each weight of 2 bytes, it is at `flop_per_second / bytes_per_second` tokens, 200 for the chip above. A shorter prompt than that is limited by the memory too.

### What the cache adds

Each token leaves a key and a value in every layer, and each step reads them all. In the example, 28,000 tokens of cache are as many bytes as the weights. So in long conversations, the steps get slower and slower, although each writes only one token.

## Explanation

A sum over the steps is fine, since an answer has at most some thousand tokens. In a formula, one would use that the reading grows by the same amount from step to step.

The result explains much of how large models are served. Several conversations [are put into one batch](inf-batch-throughput-latency-tradeoff), so that a read weight is used more often. Weights and caches are [stored in fewer bits](inf-quant-int4-groupwise), because fewer bytes mean less waiting. Some systems even give the two parts to different machines, one with much arithmetic for the prompts, and one with much bandwidth for the answers.

Real chips reach neither of their two numbers. For a comparison this matters little, as long as both are missed by about the same factor.

## Afterwards

<details>
<summary>What limits the prefill of a long prompt, and what limits the decoding for one conversation?</summary>

The prefill is limited by arithmetic, the decoding by the memory bandwidth.

</details>

<details>
<summary>Why do the last tokens of a long answer come more slowly than the first ones?</summary>

Each step reads the cache of all tokens so far, and this gets larger with every token.

</details>

<details>
<summary>A new chip has three times the operations per second and the same memory. What changes for a chat with short prompts and long answers?</summary>

Almost nothing. The time goes into reading the weights and the cache.

</details>
