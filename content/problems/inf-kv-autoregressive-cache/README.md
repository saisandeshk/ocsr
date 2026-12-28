---
name: inf-kv-autoregressive-cache
title: "The KV cache: never compute a word twice"
tags: [inference, kv-cache, attention, decoding]
difficulty: Intermediate
---

## Statement

A model writes one word at a time. Each new word attends to all words before it, and for that it needs their keys and values. These do not change any more: with a causal mask, no word ever sees what comes later. So they are computed once and kept. The prompt fills the cache in one go, called prefill, and after that every new word costs one row.

You build the cache for one attention head, and then a run that uses it.

- `KVCache(capacity, d_k, d_v)` reserves room for `capacity` words at the start. `len(cache)` is the number of words in it. `cache.append(k, v)` stores the keys `(n, d_k)` and values `(n, d_v)` of one or more words. It returns all keys and all values stored so far, `(len, d_k)` and `(len, d_v)`.
- `autoregressive_decode_with_cache(X_prompt, W_Q, W_K, W_V, new_tokens)` takes the vectors of the prompt, `(T, d)`, three matrices, and a list of vectors `(d,)`, the words that come one after the other. It returns a dict:
  - `"prefill_output"`: causal attention over the prompt, `(T, d_v)`,
  - `"generated_outputs"`: the output for each new word, `(n, d_v)`,
  - `"final_cache_len"`: the number of words in the cache at the end.

Attention is $\text{softmax}(QK^\top / \sqrt{d_k})\,V$ as always. `softmax_last_axis(Z)` is there for you.

### Example

Two words in the prompt, two new ones. The last output is the same as for the whole text at once, and only the last word was multiplied with the matrices for it.

```python
rng = np.random.default_rng(0)
W_Q, W_K, W_V = rng.normal(size=(3, 4, 4))
text = rng.normal(size=(4, 4))
new = [text[2], text[3]]
run = autoregressive_decode_with_cache(text[:2], W_Q, W_K, W_V, new)
print(run["generated_outputs"].round(3), run["final_cache_len"])
whole = autoregressive_decode_with_cache(text, W_Q, W_K, W_V, [])
print(whole["prefill_output"][-1].round(3))
```

```text output
[[-0.995  0.642 -0.495  0.074]
 [-1.471  2.674  0.597 -1.501]] 4
[-1.471  2.674  0.597 -1.501]
```

### Rules

- The cache reserves its memory once. `append` returns views into it and copies only what is new.
- Going over the capacity is a `ValueError`, and then the cache stays as it was.
- Without new words, `"generated_outputs"` has the shape `(0, d_v)`.

### Hints

<details>
<summary>Hint 1: what a new word needs</summary>

For the output of the last word you need one query, all keys and all values. Which of them are new?

</details>

<details>
<summary>Hint 2: room that is already there</summary>

The array has `capacity` rows, of which `len(cache)` are filled. Into which slice do `n` new rows go, and which slice do you return?

</details>

<details>
<summary>Hint 3: where is the mask</summary>

The prompt is computed at once and needs a causal mask. What is in the cache when a new word looks at it? Does it need a mask?

</details>

## Explanation

Without a cache, step $t$ computes keys and values for all $t$ words and throws them away again. Over a text of $n$ words that is a number of rows that grows with $n^2$. With the cache it is $n$. What still grows is attention itself: word $t$ compares its query with $t$ keys.

The check of the capacity must be your own. One row written behind the end is broadcast into 0 rows, and NumPy loses the word without an error.

A cache built with `np.vstack` works and hides the same problem again: each step copies everything into a new array. Memory reserved in advance avoids this, and the views `K[:n]` cost nothing. The price is that somebody has to know the capacity beforehand, and that short texts leave most of it empty. [Paged attention](inf-kv-paged-attention) is the answer to that.

A new word needs no mask, because nothing that comes later is in the cache. Forgetting the mask in the prefill is the mistake that goes unnoticed: the outputs of the last prompt word are right, since it may see everything anyway, and only the others are wrong.

In `transformers` this is `past_key_values`. `DynamicCache` concatenates at each step, and `StaticCache` reserves the room at the start, which `torch.compile` needs because shapes must not change.

## Afterwards

<details>
<summary>Why may keys and values of earlier words be kept?</summary>

With a causal mask no word sees later ones, so nothing in its own key or value changes when the text grows.

</details>

<details>
<summary>What happens in the prefill, and what in each later step?</summary>

Prefill: the whole prompt at once, with a causal mask. Later: one query against all stored keys, and one new row in the cache.

</details>

<details>
<summary>Why is a cache not built by concatenating?</summary>

Every step would copy all rows. Reserved memory takes the new row alone.

</details>
