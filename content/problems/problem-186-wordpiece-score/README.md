---
name: problem-186-wordpiece-score
title: Often together, seldom apart
tags: [language-models, tokenization]
difficulty: Intermediate
---

## Statement

[Byte pair encoding](seq-tokenization-bpe-single-merge) glues the pair that appears most often. In English that is a pair such as `e n`, two letters that also stand everywhere else without each other. WordPiece, the tokenizer of BERT, asks another question: how much more often do the two stand together than their own frequencies would suggest?

$$\text{score}(a, b) = \frac{\text{count}(a\,b)}{\text{count}(a) \cdot \text{count}(b)}$$

Here $\text{count}(a\,b)$ says how often $b$ comes right after $a$ inside of a word, and $\text{count}(a)$ how often the piece $a$ appears at all.

A piece that does not begin its word carries the mark `##`, so *ten* is `t ##e ##n`. `split(word)` in the starter does that. The corpus is a dictionary `words` from a word, as a tuple of pieces, to the number of times that it appears.

- `pair_scores(words)` returns a dictionary from each pair of neighbors to its score.
- `next_piece(words)` returns the new piece that the best pair makes, as a string.

### Example

`##e ##n` is the most frequent pair, with 19 places. But `##e` stands in 30 places, most of them without an `##n` behind it. After `q` there is always a `u`.

```python
words = {split("seen"): 9, split("ten"): 8, split("sit"): 5,
         split("queen"): 2, split("quit"): 2}
scores = pair_scores(words)
print(round(scores["##e", "##n"], 3), scores["q", "##u"])
print(next_piece(words))
```

```text output
0.033 0.25
qu
```

### Rules

- Every place counts: a word that appears 9 times and has the piece `##e` twice adds 18 to the count of `##e`.
- `e` and `##e` are two different pieces.
- The score is computed with a single division, `together / (a * b)`, so that equal scores are equal numbers.
- If several pairs have the highest score, the one that appears more often wins. If that is equal too, the first one in the order of Python's tuples.
- The new piece keeps the mark of its first part and loses that of the second: `q` and `##u` make `qu`, `##i` and `##t` make `##it`.
- There is at least one pair. `words` is not changed.

### Hints

<details>
<summary>Hint 1: two counters, one pass</summary>

One counter for the pieces, one for the pairs. By how much does each go up for a word that appears 9 times?

</details>

<details>
<summary>Hint 2: three things in one key</summary>

`min` with a key that is a tuple compares the first entry, then the second, then the third. Which signs do the score and the count need, so that the largest comes first?

</details>

## Theory

### Compared with chance

Take a corpus of $N$ pieces. If you draw two places at random, the chance to get first $a$ and then $b$ is $\frac{\text{count}(a)}{N} \cdot \frac{\text{count}(b)}{N}$. If the order of the pieces meant nothing, the pair would stand in about $\text{count}(a)\,\text{count}(b)/N$ places. So

$$N \cdot \text{score}(a, b) = \frac{\text{count}(a\,b)}{\text{count}(a)\,\text{count}(b) / N}$$

is how many times more often the pair appears than by chance. Its logarithm is called pointwise mutual information. $N$ is the same for all pairs, so it can be left out.

### Why rare pieces win

A pair cannot appear more often than either of its parts. So the score is at most $1/\text{count}(a)$ and at most $1/\text{count}(b)$. A frequent piece can never get a high score, and two pieces that appear once in the whole corpus, side by side, get a 1, the highest score there is. A single typing error is enough for that. This is why trainers leave out pairs below a minimal count.

## Explanation

For byte pair encoding, one counter is enough. WordPiece also needs that of the single pieces, and both have to be weighted with the number of times that the word appears.

If you compute `together / a / b`, two divisions round twice, and two scores that are equal as fractions can differ in the last digit. Then the tie is decided by rounding.

What Google used to train BERT's vocabulary was never published. The rule here is the one that the library of Hugging Face describes, and the most common account of it. When a finished WordPiece vocabulary is used, the scores are gone: a new word is cut by taking the longest piece that fits, again and again, and if at some place nothing fits, the whole word becomes `[UNK]`.

## Afterwards

<details>
<summary>What does WordPiece look at that byte pair encoding does not?</summary>

How often the two parts appear at all. A pair scores high if its parts are seldom seen apart, even if the pair itself is not frequent.

</details>

<details>
<summary>Which pair gets the highest possible score of 1, and why is that a problem?</summary>

Two pieces that appear once in the corpus, next to each other. A single typing error does that, so rare pairs have to be left out by a minimal count.

</details>
