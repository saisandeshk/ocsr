---
name: seq-tokenization-bpe-full-training-loop
title: A tokenizer is a list of merges
tags: [language-models, tokenization]
difficulty: Intermediate
---

## Statement

[One merge](seq-tokenization-bpe-single-merge) glues the most frequent pair together. Do it a few thousand times, and you have trained a tokenizer. What you keep of it is not the merged text but the list of the merges in their order. With that list you can cut up any new text in the same way.

- `train_bpe(corpus, num_merges)` merges `num_merges` times and returns `(corpus, merges)`: the corpus after the last merge, and the list of all pairs in the order in which they were merged.
- `apply_merges(tokens, merges)` takes the letters of a new word and returns its pieces.

`bpe_single_merge_step` and `merge_pair` are there for you.

### Example

Learned from three words, used for two that were not among them. `lowest` finds `lowe` again. `slot` finds nothing: its `l` and `o` were never glued together without a `w`.

```python
corpus, merges = train_bpe([list("low"), list("lower"), list("lowered")], 4)
print(merges)
print(apply_merges(list("lowest"), merges), apply_merges(list("slot"), merges))
```

```text output
[('o', 'w'), ('l', 'ow'), ('low', 'e'), ('lowe', 'r')]
['lowe', 's', 't'] ['s', 'l', 'o', 't']
```

### Rules

- Each merge starts from the corpus that the one before has left.
- When every word is a single piece, there is nothing left to merge. The training then ends early, with fewer merges.
- `apply_merges` applies the merges in the order in which they were learned. What is passed in stays as it is.

### Hints

<details>
<summary>Hint 1: the loop</summary>

What does the step return, and which part of it does the next step need?

</details>

<details>
<summary>Hint 2: nothing left to merge</summary>

The step looks for the largest of all pairs. What does it do when there are none? How can you see beforehand that no word has two pieces any more?

</details>

<details>
<summary>Hint 3: one word is a small corpus</summary>

`merge_pair` wants a list of words. Give it a list with one, and take that one out of the result.

</details>

## Theory

### Why the order matters

A later merge often uses what an earlier one has made. `("lo", "w")` finds nothing before `("l", "o")` has made a `lo`. And where two merges compete for the same letter, the earlier one gets it: from `a b c`, `("b", "c")` first makes `a bc`, and `("a", "b")` first makes `ab c`. A new text is cut like the training text only if everything happens in the same order.

### How many merges?

With none, the vocabulary is the alphabet, and texts are long. With each merge it grows by one token, and texts get shorter. At some point the new tokens are so rare that the model hardly sees them. GPT-2 stopped after 50,000 merges, and newer models take 100,000 to 200,000, mostly for the sake of other languages and of code.

The number has a price at both ends: every token is a row in the table of embeddings and in the last layer, and every token that a text is longer makes attention more expensive.

## Explanation

Going through all merges for every word is slow for a list of 50,000. A fast encoder looks at the pairs that the word has, finds the one that was learned first, merges it, and repeats that until none of its pairs is in the list. The result is the same.

`merges` is all that has to be saved. The vocabulary follows from it: the letters, and the two parts of each merge glued together.

What is not in the training text is not well cut. A tokenizer that has learned from English needs two or three times as many tokens for the same sentence in Hindi. Whoever uses such a model pays more there, and has less room in the context.

## Afterwards

<details>
<summary>What do you have to save of a trained byte pair tokenizer?</summary>

The list of merges in their order. Everything else follows from it.

</details>

<details>
<summary>What gets better and what gets worse when a tokenizer has more merges?</summary>

Texts have fewer tokens, so attention costs less and more fits into the context. The tables for the embeddings and the output grow, and rare tokens are learned badly.

</details>

<details>
<summary>Why must the merges be applied in the order in which they were learned?</summary>

Later ones use pieces that earlier ones have made, and where two want the same letter, the earlier one had it in training as well.

</details>
