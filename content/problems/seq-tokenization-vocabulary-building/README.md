---
name: seq-tokenization-vocabulary-building
title: A number for each word, and one for all others
tags: [language-models, tokenization]
difficulty: Beginner
---

## Statement

After [cutting](seq-tokenization-whitespace-char), each piece needs a number, because the first layer of a language model is a table and the number is the row to look up. A table has a fixed length. So one has to decide which pieces get a row of their own, and what happens to the rest.

- `build_vocabulary(token_lists, min_freq=1, unk_token="<unk>")` takes a list of texts, each cut into pieces, and returns a dictionary from piece to number. `unk_token`, "unknown", always has the number 0. After it come all pieces that appear at least `min_freq` times in all texts together, the most frequent first. Pieces that are equally frequent come in alphabetical order.
- `encode_with_unk(tokens, vocab, unk_token="<unk>")` returns the numbers of the pieces. A piece without a number gets that of `unk_token`.

### Example

`b` is there three times, `a` and `c` twice each, `d` once.

```python
vocab = build_vocabulary([["b", "a", "c"], ["b", "c", "b", "a", "d"]], min_freq=2)
print(vocab)
print(encode_with_unk(["a", "d", "b", "z"], vocab))
```

```text output
{'<unk>': 0, 'b': 1, 'a': 2, 'c': 3}
[2, 0, 1, 0]
```

### Rules

- The numbers run from 0 without a gap.
- If `unk_token` itself appears in the texts, it keeps the number 0 and gets no second one.
- `encode_with_unk` never fails because of a piece that it does not know.

### Hints

<details>
<summary>Hint 1: count over all texts</summary>

A `Counter` can be updated with one text after the other.

</details>

<details>
<summary>Hint 2: two orders in one</summary>

Large counts first, but letters from a to z. A key can be a pair, and tuples are compared from left to right. How do you turn the order of the numbers around, and only that?

</details>

<details>
<summary>Hint 3: the next number</summary>

When you add a piece to the dictionary, how many are in it already?

</details>

## Theory

### How many words does one need?

In every language a few words make up most of a text, and very many appear only once. The word at place $r$ of the list is there about $1/r$ as often as the first one. For English, the 10,000 most frequent words cover well above nine tenths of a text, and half of all different words in a large collection appear a single time.

So a limit on the frequency removes many rows from the table and few pieces from the text. A row for a word that was seen once would teach the model nothing anyway.

### What is lost

Every unknown piece becomes the same 0. "Mr. Zyx met Mrs. Qpr" turns into "Mr. `<unk>` met Mrs. `<unk>`", and nothing brings the names back. Names, rare words and typing mistakes are often what a sentence is about. That is why newer models cut into parts of words and do not need this number.

## Explanation

`sorted(counts, key=lambda t: (-counts[t], t))` orders by both at once. `counts.most_common()` orders by the count alone and leaves equal ones in the order in which they were met. The numbers would then depend on which text came first, and a model that was trained with one numbering cannot be used with another.

The vocabulary belongs to a model as much as its weights do. Save both together. A model that gets numbers from another vocabulary reads something, and it is not your text.

`vocab.get(token, unknown)` looks up and falls back in one step.

## Afterwards

<details>
<summary>Why are pieces with the same frequency put into a fixed order?</summary>

So that the same texts always give the same numbers. The weights of a model belong to a numbering, and with another one it reads something else.

</details>

<details>
<summary>What does a model with an unknown token lose, and how do newer models avoid it?</summary>

All rare words and names become the same token and cannot be told apart. Newer models cut unknown words into smaller parts that have a number.

</details>
