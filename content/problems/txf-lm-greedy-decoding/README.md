---
name: txf-lm-greedy-decoding
title: "Writing word by word, until every text is finished"
tags: [llm, decoding, inference]
difficulty: Intermediate
---

## Statement

A language model only does one thing: it scores the next word. To write, one takes the word with the highest score, puts it behind the text, and asks again. This is called greedy decoding.

A model says that it is done with a special word, the end token. In a batch, the texts are finished at different times. A finished text has to wait for the others, and the words that the model would go on to write must not get into it.

Write `greedy_decode(token_ids, token_embedding_table, blocks_params, num_heads, tied, output_weight, num_new_tokens, end_token=None)`. It returns the texts, `(B, T)`, with at most `num_new_tokens` new words behind them.

`full_lm_forward(token_ids, table, blocks_params, num_heads, tied, output_weight, mask=mask)` returns the logits `(B, T, V)`, and `build_causal_mask(T)` returns the mask. Both are there for you.

### Example

Two texts are continued together. With 6 as the end token, the first text ends after two words and is filled with 6, and the second one goes on as before.

```python
rng = np.random.default_rng(104)
E, W = rng.normal(size=(8, 16)), rng.normal(size=(8, 16))
model = E, [], 1, False, W
ids = np.array([[1, 2], [3, 4]])
print(greedy_decode(ids, *model, 5))
print(greedy_decode(ids, *model, 5, end_token=6))
```

```text output
[[1 2 0 6 5 1 0]
 [3 4 2 5 1 0 1]]
[[1 2 0 6 6 6 6]
 [3 4 2 5 1 0 1]]
```

### Rules

- Once a text has written its end token, it only gets more end tokens.
- An end token that was in the text from the start does not finish it.
- As soon as all texts are finished, the writing stops. The result then has fewer than `num_new_tokens` new columns.
- Without an end token, there are always `num_new_tokens` new words. If two words have the same score, the lower number wins.
- `token_ids` stays as it was.

### Hints

<details>
<summary>Hint 1: which scores</summary>

The model returns scores at every position. Which of them say what comes behind the text?

</details>

<details>
<summary>Hint 2: remember who is finished</summary>

One truth value per text is enough. When does it become true, and what does it change about the next word?

</details>

<details>
<summary>Hint 3: when to look</summary>

If the last text has written its end token in this round, is another round needed? Where in the loop do you ask?

</details>

## Explanation

`finished` holds one truth value per text. For finished texts, the choice of the model is replaced by the end token. After that, `finished` is updated from the new words alone, so an end token in the prompt has no effect. A chat consists of several turns, and each one ends with that word, so it stands in nearly every prompt.

Stopping early is what saves the time. Without the test at the end of the loop, every request would run to its limit, although the answer is long since complete. In a batch, the longest answer still decides for all, and that is the reason for [continuous batching](inf-batch-continuous-batching).

The whole text is sent through the model for each word, which computes everything again that was computed before. The [cache of keys and values](inf-kv-autoregressive-cache) removes this and returns the same words.

Taking the best word each time does not give the most likely text. A good first word can lead to a dead end, which [beam search](txf-lm-beam-search-decoding) tries to avoid. Greedy texts also like to repeat themselves, and so [sampling](txf-lm-temperature-topk-sampling) is more common for longer answers.

`generate` in the Transformers library does the same as this loop, with `eos_token_id` and `pad_token_id` as names for the end and the filler.

## Afterwards

<details>
<summary>What does greedy decoding do?</summary>

It always takes the word with the highest score, puts it behind the text, and asks the model again.

</details>

<details>
<summary>What happens to a text in a batch that is finished before the others?</summary>

It is filled up with the end token, and what the model says about it is ignored. The loop ends when all texts are finished.

</details>
