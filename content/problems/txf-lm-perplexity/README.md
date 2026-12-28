---
name: txf-lm-perplexity
title: "Perplexity: among how many words does the model hesitate?"
tags: [llm, evaluation]
difficulty: Beginner
---

## Statement

A loss of 3.2 says little to a person. Raised to the power of $e$, it can be read:

$$\text{perplexity} = e^{\text{loss}}$$

A model with a perplexity of 25 is as unsure, on average, as somebody who picks among 25 equally likely words. Papers report this number for whole collections of texts, and there it is often computed wrongly: texts have different lengths, and it is the word that counts, not the text.

- `perplexity(loss)` returns the perplexity for a mean loss, a `float`.
- `perplexity_from_logits(logits, token_ids)` returns it for a batch of texts of one length, `(..., T, V)` and `(..., T)`.
- `corpus_perplexity(texts)` returns it for a list of pairs `(logits, token_ids)`, with the shapes `(T, V)` and `(T,)` and another $T$ for each pair. Every predicted word of the whole list has the same weight.

`next_token_cross_entropy_loss(logits, token_ids)` returns the [mean loss](txf-lm-next-token-cross-entropy) and is there for you.

### Example

A long text that the model predicts well, and a very short one that it does not. The mean of both perplexities is over 50, although 9 of 10 words came as no surprise.

```python
sure, lost = np.zeros((10, 100)), np.zeros((2, 100))
sure[:, 7] = 20.0
texts = [(sure, np.full(10, 7)), (lost, np.array([7, 7]))]
each = [perplexity_from_logits(*text) for text in texts]
print([round(p, 3) for p in each], round(sum(each) / 2, 3))
print(round(corpus_perplexity(texts), 3))
```

```text output
[1.0, 100.0] 50.5
1.585
```

### Rules

- A text of $T$ words has $T - 1$ predicted words. The first one is given.
- Every text has at least two words.

### Hints

<details>
<summary>Hint 1: which mean</summary>

The perplexity of everything is $e$ to the power of one mean. Over what is this mean taken?

</details>

<details>
<summary>Hint 2: from a mean back to a sum</summary>

The function that you have gives the mean of each text. What do you multiply it with, to get the sum of the losses?

</details>

## Explanation

The losses are added first, and the exponential comes last. Averaging perplexities is wrong twice. A text of two words gets the weight of a text of two thousand. And $e^x$ grows so fast that a few bad texts decide the result: in the example, a single surprising word lifts the mean from 1 to over 50.

The mean of the losses of the texts, not weighted by their lengths, makes only the first of the two mistakes. It often stands in training programs that evaluate in batches, since the last batch is smaller and gets the same weight.

A perplexity of 1 means that the model was certain of every word and right. A model that knows nothing has the perplexity $V$. More is possible too, for a model that is sure and wrong.

The number depends on what a "word" is. With a larger vocabulary, texts have fewer and harder tokens, so the perplexity rises, although the model is no worse. Two models can only be compared this way if they cut texts into the same tokens. Otherwise one divides the total loss by the number of bytes of the text, which does not depend on the model.

## Afterwards

<details>
<summary>What does a perplexity of 25 mean?</summary>

On average, the model is as unsure as somebody who picks among 25 equally likely words.

</details>

<details>
<summary>How do you get the perplexity of a collection from texts of different lengths?</summary>

Add up the losses of all words, divide by their number, and take the exponential at the very end.

</details>

<details>
<summary>When can two models not be compared by perplexity?</summary>

If they cut texts into different tokens. The one with the larger vocabulary has fewer, harder ones.

</details>
