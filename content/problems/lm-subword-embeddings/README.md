---
name: lm-subword-embeddings
title: "A vector for a word never seen"
tags: [embeddings, fasttext, tokenization]
difficulty: Beginner
---

## Statement

A table with a vector for each word has nothing to say about a word that is not in it: a rare form, a new name, a typing error. FastText builds the vector of a word from its pieces instead. *Unhappily* may be new, but `unh`, `happ` and `ily>` are not.

**The pieces.** `char_ngrams(word, n_min, n_max)` puts `<` before the word and `>` after it, and returns a list of all pieces of `n_min` to `n_max` characters, brackets included. The whole word in its brackets is the last piece, unless it is in the list already.

**The vector.** `subword_embedding(word, table, n_min, n_max, dim)` looks the pieces up in `table`, a dictionary from a piece to its vector `(dim,)`. It returns the mean of the vectors that it finds, `(dim,)`.

### Example

The table knows four pieces of *cat*. *Cats* was never seen, but it shares three of them, and their mean is its vector. The brackets tell `at>`, the end of a word, from an `at` in the middle.

```python
print(char_ngrams("cat", 3, 4))
print(char_ngrams("cats", 3, 4))
table = {"<ca": np.array([1.0, 0.0]), "cat": np.array([0.0, 3.0]),
         "at>": np.array([9.0, 9.0]), "<cat": np.array([2.0, 0.0])}
print(subword_embedding("cats", table, 3, 4, dim=2))
```

```text output
['<ca', 'cat', 'at>', '<cat', 'cat>', '<cat>']
['<ca', 'cat', 'ats', 'ts>', '<cat', 'cats', 'ats>', '<cats>']
[1. 1.]
```

### Rules

- The pieces come by length, short ones first, and for each length from left to right.
- A piece that appears twice in a word is in the list twice, and counts twice in the mean.
- Pieces that are not in the table are left out: they count neither for the sum nor for the number.
- If no piece is in the table, the result is a vector of zeros.
- The table stays as it was.

### Hints

<details>
<summary>Hint 1: how many pieces there are</summary>

A text of 5 characters has 3 pieces of 3 characters. How many of length $n$ does a text of length $L$ have, and what happens to your formula if $n$ is larger than $L$?

</details>

<details>
<summary>Hint 2: two loops, one line</summary>

The outer loop is over the lengths and the inner one over the starts. In a list comprehension they stand in the same order as you would write them one below the other.

</details>

<details>
<summary>Hint 3: first look up, then count</summary>

Collect the vectors that exist, and then take their mean. If the list is empty there is nothing to take the mean of.

</details>

## Explanation

`range(len(text) - n + 1)` gives the starts of all pieces of length `n`. If the word is shorter than that, the range is empty, and no case is needed for it. The bracketed word is added at the end for words that are longer than `n_max`. With it, a frequent word keeps a vector of its own beside those of its pieces.

The mean is taken over what was found. If you divide by the number of all pieces, a word with many unknown pieces gets a short vector, and its length says something about your table instead of about the word.

FastText takes pieces of 3 to 6 characters. A big collection of texts has many millions of them, so it does not store a vector for each: it computes a number from the characters of a piece, and all pieces with the same number share one of two million vectors. That way even a piece never seen has one.

Language models today solve the same problem with another cut. Their tokenizers split a rare word into pieces that are in the vocabulary, but the pieces do not overlap, and the model reads them one after the other instead of taking a mean.

## Afterwards

<details>
<summary>How does FastText get a vector for a word that was not in its training text?</summary>

It takes the mean of the vectors of the word's pieces of 3 to 6 characters. Many of them appeared in other words.

</details>

<details>
<summary>What are the brackets around the word for?</summary>

They mark its start and its end. `at>` at the end of a word is another piece than `at` inside of one, so endings get vectors of their own.

</details>
