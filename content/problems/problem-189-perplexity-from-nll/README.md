---
name: problem-189-perplexity-from-nll
title: The better model has the higher perplexity
tags: [evaluation, language-models, tokenization]
difficulty: Beginner
---

## Statement

Two models read the same text. One reads it letter by letter and hesitates among 3 letters on average. The other one reads pieces of words and hesitates among 18. Is the first one better? Not at all: it has to guess four times as often. [Perplexity](txf-lm-perplexity) counts per token, and the two have different tokens. A fair comparison needs a unit that both share, and that is the *byte* of the text.

Both functions get `logprobs`, the natural logarithm of the probability that the model gave to each token of the text, $(T,)$.

- `perplexity(logprobs)` returns $e$ to the power of the mean loss for a token. The loss of a token is its negative log-probability.
- `bits_per_byte(logprobs, text)` returns the loss of the whole text in bits, divided by the number of bytes that the text has in UTF-8. A loss in natural units becomes bits when it is divided by $\ln 2$.

### Example

A text of 69 bytes, once in letters and once in pieces of words.

```python
text = "Sadie's café opens at nine, and closes when the last guest has left."
letters = np.full(68, -1.1)
pieces = np.full(17, -2.9)
for logprobs in (letters, pieces):
    print(round(perplexity(logprobs), 1), round(bits_per_byte(logprobs, text), 2))
```

```text output
3.0 1.56
18.2 1.03
```

### Rules

- `text` has at least one letter, and $T$ is at least 1.
- Both results are floats.

### Hints

<details>
<summary>Hint 1: a sum and a mean</summary>

One of the two functions needs the mean over the tokens. The other one needs the total loss, since it brings its own number to divide by.

</details>

<details>
<summary>Hint 2: letters and bytes</summary>

The é takes two bytes. What does `text.encode()` return?

</details>

## Theory

### What a bit per byte means

A model that predicts text can be used to compress it: tokens that it finds likely get a short code, and unlikely ones a long one. The best code for a token with the probability $p$ has $\log_2 \frac1p$ bits. So the total loss in bits is the size of the compressed text, up to a few bits.

Plain text has 8 bits for each byte. The usual programs for compressing files, such as `gzip`, get English to between 2 and 3. A good language model gets below 1. That is a comparison which means something, and it does not depend on how the model cuts the text into pieces.

### Which comparisons are fair

Perplexities may be compared if the tokenizer is the same and the text too. With another tokenizer, the number of tokens changes, and with it the unit. If a model with a larger vocabulary has a higher perplexity, that says nothing yet.

Bits per byte may be compared between all models, as long as they read the same text. The text has to be the same down to spaces and line ends.

## Explanation

The two numbers belong together. With $T$ tokens and $B$ bytes, bits per byte are

$$\frac{T}{B} \cdot \log_2(\text{perplexity})$$

The first factor says how many tokens the text needs, and here the larger vocabulary has its advantage. In the example, the second model hesitates among six times as many tokens, and still it needs a third fewer bits.

Dividing by the number of letters would be possible too. Bytes are the usual choice since they mean the same in every language and for every program. In Chinese, one sign has three bytes, so bits per byte look smaller there. Compare within a language.

## Afterwards

<details>
<summary>When may one compare the perplexities of two models?</summary>

If both use the same tokenizer and read the same text. Otherwise "per token" means something else for each.

</details>

<details>
<summary>What do bits per byte have to do with compression?</summary>

The loss of a model in bits is the size to which one could compress the text with it. So a lower number is a better model, whatever its tokens are.

</details>
