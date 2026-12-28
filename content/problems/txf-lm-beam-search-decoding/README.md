---
name: txf-lm-beam-search-decoding
title: "Beam search: do not bet everything on the first word"
tags: [llm, decoding, search]
difficulty: Advanced
---

## Statement

[Taking the best word each time](txf-lm-greedy-decoding) can miss the best text. The second-best word at the start may lead to a continuation that is far more likely as a whole. Trying all texts is impossible, since there are $V^n$ of them. Beam search is the way between: it keeps the best few beginnings, extends each of them by every word, and keeps the best few of the results.

```text
beams     words      scores of all 2 × V beginnings      keep the best 2
"a"   →   a b c      -1.1   -0.4   -2.0                  "a b"   -0.4
"b"   →   a b c      -0.9   -3.0   -1.5                  "b a"   -0.9
```

The score of a text is the logarithm of its probability, which is a sum: $\log p$ of each word, given all words before it.

- `sequence_log_prob(token_ids, token_embedding_table, blocks_params, num_heads, tied, output_weight)` returns the score of a text `(1, T)`, a `float`. The first word is given and does not count.
- `beam_search_decode(token_ids, …, num_new_tokens, beam_width)` takes the same arguments and these two, and returns the best text that it found, `(1, T + num_new_tokens)`. The text that it starts from has the score 0.

`full_lm_forward(token_ids, table, blocks_params, num_heads, tied, output_weight, mask=mask)` returns logits `(B, T, V)`, and `build_causal_mask(T)` the mask. Both are there for you.

### Example

A width of 1 is the greedy way. A width of 3 begins with another word, and the text as a whole is nearly three times as likely.

```python
rng = np.random.default_rng(117)
E, W = rng.normal(size=(6, 8)), rng.normal(size=(6, 8))
model = E, [], 1, False, W
for width in (1, 3):
    text = beam_search_decode(np.array([[2]]), *model, 4, width)
    print(width, text[0], round(sequence_log_prob(text, *model), 3))
```

```text output
1 [2 2 2 5 4] -2.616
3 [2 5 3 4 4] -1.611
```

### Rules

- The beams compete with each other. One beam can have several descendants, and another none.
- All beams go through the model as one batch: at most one call of `full_lm_forward` for each new word.
- In the first round there may be fewer than `beam_width` beginnings. Then all of them stay.

### Hints

<details>
<summary>Hint 1: a table of all candidates</summary>

If you keep `K` beams, there are `K * V` candidates. What is the score of beam `k` followed by word `v`? Write it as a table `(K, V)`.

</details>

<details>
<summary>Hint 2: from a place in the table back to beam and word</summary>

Sort the flat table and take the best places. `np.unravel_index` turns each into a row and a column. What does the row mean, and what the column?

</details>

<details>
<summary>Hint 3: rebuild the beams</summary>

The new beams are rows of the old ones, each with a word behind it. Rows may repeat. Don't forget to take their scores along.

</details>

## Explanation

`scores[:, None] + log_p` is the table of all candidates. Everything that follows is choosing its largest entries. Taking the best word of each beam separately would be a different method: the beams would never compete, and all of them would end near where they began.

Logarithms are added because products of probabilities get too small. 200 words with a probability of 0.01 each make $10^{-400}$, which a `float` rounds to 0. All texts would then have the same score.

It is enough to look at the `beam_width` best words of each beam, as many programs do, because a beam cannot have more descendants than that. With NumPy, the full table is shorter to write and hardly slower.

If the width is so large that nothing is ever thrown away, beam search finds the best text for certain. The tests use this. For smaller widths there is no guarantee. It is even possible that a wider search returns a worse text, because a beginning that would have turned out well is pushed out by others.

For translation, widths of 4 to 10 were common for years. For free text, the most likely text is not the best one: it is short, bland, and repeats itself. Texts of different lengths also need [a fair score](problem-163-length-normalized-beam-search).

## Afterwards

<details>
<summary>How does beam search differ from greedy decoding?</summary>

It keeps several beginnings, extends all of them by every word, and keeps the best of all results. A width of 1 is greedy decoding.

</details>

<details>
<summary>Why are logarithms of probabilities added up and not probabilities multiplied?</summary>

The product for a long text is so small that it is rounded to 0. The sum of logarithms is not.

</details>

<details>
<summary>Does beam search find the most likely text?</summary>

Only if it never has to throw a beginning away. Otherwise the best text may start with one that looked bad.

</details>
