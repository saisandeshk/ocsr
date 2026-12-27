---
name: seq-tokenization-bpe-single-merge
title: The pair that appears most often
tags: [language-models, tokenization]
difficulty: Intermediate
---

## Statement

[Whole words](seq-tokenization-vocabulary-building) are too many, and single letters say too little. Byte pair encoding finds the pieces in between without knowing any language. It starts with letters and repeats one step: look for the two neighbors that stand side by side most often, and glue them together everywhere. `t` and `h` become `th`, later `th` and `e` become `the`. This problem builds that step.

A corpus is a list of words, each a list of pieces.

- `get_pair_frequencies(corpus)` returns a `Counter` that says for each pair of neighbors, a tuple, how often it appears in all words together.
- `merge_pair(corpus, pair)` returns a new corpus in which the pair is one piece wherever it appears.
- `bpe_single_merge_step(corpus)` finds the most frequent pair, merges it, and returns `(new_corpus, pair)`. If several are equally frequent, it takes the one that comes last in alphabetical order.

### Example

`l` and `o` are neighbors in all three words.

```python
corpus = [["l", "o", "w"], ["l", "o", "t"], ["s", "l", "o", "w"]]
print(get_pair_frequencies(corpus).most_common(2))
new_corpus, pair = bpe_single_merge_step(corpus)
print(pair, new_corpus)
```

```text output
[(('l', 'o'), 3), (('o', 'w'), 2)]
('l', 'o') [['lo', 'w'], ['lo', 't'], ['s', 'lo', 'w']]
```

### Rules

- Two pieces of different words are not neighbors.
- `merge_pair` goes from left to right, and a piece can be glued only once. From `a a a`, the pair `("a", "a")` makes `aa a`.
- The corpus that is passed in stays as it is. In every example that is tested, there is at least one pair.

### Hints

<details>
<summary>Hint 1: all pairs of a word</summary>

`zip` of a word with itself, moved by one, gives them. A `Counter` can be updated with it.

</details>

<details>
<summary>Hint 2: gluing while you walk</summary>

Go through a word with a place $i$. If the pair stands at $i$ and $i + 1$, take both and go on two places. Otherwise take one and go on one. What about the last piece?

</details>

<details>
<summary>Hint 3: the largest, by two things</summary>

`max` with a key that is a pair of the count and the pair itself decides by the count first, and then by the alphabet.

</details>

## Theory

### Why this finds good pieces

Every merge replaces two tokens by one wherever the pair appears. The most frequent pair makes the text shorter than any other would. So the method is a way to compress a text, and it was invented for that in 1994. What compresses well also happens to be what a model can use: endings such as `ing`, whole frequent words, common beginnings.

The merges are remembered in their order. They are the tokenizer. The 50,257 tokens of GPT-2 are 256 bytes, 50,000 merges and one special token.

### Bytes instead of letters

Real tokenizers do not start with letters but with the bytes of the text. There are 256 of them, so nothing can ever be unknown: any text in any alphabet can at worst be written byte by byte.

## Explanation

The pair `("a", "a")` in `a a a` is counted twice, but merging can use only one of the two, since the middle `a` is gone after that. The counts are therefore a little too high for such pairs. Everybody accepts that, because it changes hardly anything.

Merging must not work on the joined string. `"".join(word).replace("lo", ...)` would also find an `l` that belongs to `all` followed by an `o`: pieces that nobody has glued yet are not the same as letters inside of a piece.

A fixed rule for equal counts makes the result the same on every machine. Which rule it is does not matter, but it has to be the same for everybody who trains the same tokenizer.

Counting all pairs again after every merge is the slow way. Only the words that contain the pair have changed, so fast programs keep a list for each pair of the places where it stands.

## Afterwards

<details>
<summary>How does byte pair encoding decide which two pieces to join next?</summary>

It takes the two neighbors that appear side by side most often in the whole text.

</details>

<details>
<summary>Why does a tokenizer that starts with bytes need no token for unknown words?</summary>

Every text consists of bytes, and each of the 256 has a token. What was never merged is written byte by byte.

</details>
