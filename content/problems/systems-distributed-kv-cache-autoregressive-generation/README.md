---
name: systems-distributed-kv-cache-autoregressive-generation
title: A slow twin for the cache
tags: [inference, kv-cache, testing]
difficulty: Intermediate
---

## Statement

An optimization may change how fast a program is, and nothing else. The [cache for keys and values](inf-kv-autoregressive-cache) is a place where mistakes hide well: a row that is overwritten, a word that gets lost, a mask that covers one word too many. No such mistake stops the program. The text only becomes a little worse, and nobody knows why.

So one writes a slow twin: a version without any cache, so plain that one can see that it is right. Then both get the same input, and their outputs are compared.

- `generate_without_cache(X_prompt, W_Q, W_K, W_V, new_tokens)` does the same as `autoregressive_decode_with_cache`, which is there for you. For each new word it appends the vector to the text so far, computes causal attention over the *whole* text from the start, and keeps the last row only. It returns the same dict:
  - `"prefill_output"`: causal attention over the prompt, $(T, d_v)$,
  - `"generated_outputs"`: one output for each new word, $(n, d_v)$,
  - `"final_cache_len"`: the length of the text at the end, $T + n$.
- `first_difference(one, other)` takes two such dicts and returns the position of the first word whose outputs differ. The words of the prompt have the positions $0$ to $T - 1$, the new ones follow. If all are equal, it returns `None`.
- `outputs_match(X_prompt, W_Q, W_K, W_V, new_tokens)` runs both versions and says whether all their outputs are equal.

Attention is $\text{softmax}(QK^\top / \sqrt{d_k})\,V$ with a causal mask.

### Example

The cache agrees with its twin. Then somebody breaks the outputs from the second new word on, and the comparison says where it began.

```python
rng = np.random.default_rng(0)
W_Q, W_K, W_V = rng.normal(size=(3, 4, 4))
text = rng.normal(size=(6, 4))
prompt, new = text[:3], list(text[3:])
print(outputs_match(prompt, W_Q, W_K, W_V, new))

slow = generate_without_cache(prompt, W_Q, W_K, W_V, new)
broken = slow | {"generated_outputs": slow["generated_outputs"].copy()}
broken["generated_outputs"][1:] += 0.01
print(first_difference(broken, slow))
```

```text output
True
4
```

### Rules

- Two numbers are equal if they differ by at most $10^{-8}$.
- Without new words, `"generated_outputs"` has the shape $(0, d_v)$.
- $d_v$ may be another number than the length of the vectors.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one function for the whole text</summary>

Write causal attention over a text of any length once. The prompt needs all of its rows. A new word needs the last row for a text that is one longer each time.

</details>

<details>
<summary>Hint 2: put the outputs below each other</summary>

`np.concatenate` makes one array of $T + n$ rows from the two parts. Which rows contain a number that is too far off? What does `np.flatnonzero` give for them?

</details>

## Theory

### What the twin costs

Count the rows that are multiplied with the matrices. For a prompt of 1,000 words and an answer of 500, the cache needs 1,500 rows. The twin computes 1,001 rows for the first new word, 1,002 for the second and so on, together 626,250 with the prompt: 418 times as many. That is no problem for a test. A small random model and ten words are enough to find every mistake that the cache can have.

### Why not compare with ==

Both versions compute the same sums, but in another order. The twin multiplies a whole matrix with a matrix, the cache a single row. The library splits the two differently, and with floats, $(a + b) + c$ and $a + (b + c)$ can differ in the last digit. So bits differ even when nothing is wrong, usually by $10^{-14}$ or less. A mistake in the cache makes a difference that is many powers of ten larger, so any limit between the two works.

## Explanation

The place of the first difference says more than "no". If it is in the prompt, look at the mask. If it is the first new word, the prompt was not stored as it should be. If it comes much later, look for a limit that was reached: a capacity, a window, a block that was thrown out.

This way of testing has a name, *differential testing*. It works wherever a fast and a plain way to the same result exist: a sort written by hand against `sorted`, a program with many threads against its version with one.

## Afterwards

<details>
<summary>How does one test an optimization of which one does not know the right outputs?</summary>

Against a slow version that is plain enough to be trusted. Both get the same random inputs, and the results have to agree.

</details>

<details>
<summary>Why do the outputs with and without a cache differ in the last digits?</summary>

The same sums are computed in another order, and rounding depends on the order.

</details>
