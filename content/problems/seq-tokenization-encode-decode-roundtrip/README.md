---
name: seq-tokenization-encode-decode-roundtrip
title: There and back again
tags: [language-models, tokenization]
difficulty: Beginner
---

## Statement

A model reads numbers and answers with numbers. On both sides of it stands the tokenizer: it turns the text into numbers, and the numbers of the answer into text. If something is lost on that way, the model never sees it, and no training brings it back.

Put the parts together that you have. `whitespace_tokenize` [cuts](seq-tokenization-whitespace-char), and `encode_with_unk` [finds the numbers](seq-tokenization-vocabulary-building). Both are there for you.

- `encode(text, vocab, unk_token="<unk>")` returns the numbers of the pieces of a text.
- `build_inverse_vocab(vocab)` returns the dictionary the other way around, from number to piece.
- `decode(ids, vocab)` returns the text for a list of numbers, with one blank between two pieces.

### Example

What comes back is not quite what went in. The new line and the two blanks are gone, and nobody knows any more that it was a dog.

```python
vocab = {"<unk>": 0, "the": 1, "cat": 2, "sat": 3}
ids = encode("the  cat\nsat, the dog", vocab)
print(ids)
print(decode(ids, vocab))
```

```text output
[1, 2, 0, 1, 0]
the cat <unk> the <unk>
```

### Rules

- `decode` puts no blank at the beginning and none at the end. An empty list gives an empty text.
- A number that is not in the vocabulary is a mistake of whoever calls. `decode` then raises a `KeyError` and does not invent anything.

### Hints

<details>
<summary>Hint 1: use what is there</summary>

`encode` consists of two calls, one inside of the other.

</details>

<details>
<summary>Hint 2: turning a dictionary around</summary>

`vocab.items()` gives pairs. What do you have to do with each of them?

</details>

## Theory

### What survives the round trip?

There are two directions to ask in. From numbers to text and back, `encode(decode(ids)) == ids` holds here for all known pieces. From text to numbers and back, `decode(encode(text)) == text` holds only for texts with single blanks and known words. For a tokenizer the second one is what counts, because it says whether the model can see everything that was written.

`sat,` was unknown although `sat` is known: the comma belongs to the piece, since the text is cut at blanks only. This is how a vocabulary of whole words grows without end.

Tokenizers of today are built so that nothing is lost: the blanks go along with the pieces, and what is unknown is written in bytes. For them, `decode(encode(text)) == text` holds for every text, and a test with odd texts, several blanks, a flag, a word in Thai, belongs to every tokenizer.

## Explanation

`encode_with_unk(whitespace_tokenize(text), vocab, unk_token)` does all of the first function. The numbers in a vocabulary are different from each other, so turning it around loses nothing. With two words for one number, the later one would win without a word.

Building the inverse for every call of `decode` is wasteful when a model writes a long answer token by token. A real tokenizer builds it once and keeps it. For a list of numbers from 0 on, a plain list does the same job as a dictionary.

A model with this decoder writes `Hello , world .`, with blanks where nobody wants them. Early programs had long lists of rules to repair that.

## Afterwards

<details>
<summary>Which test shows whether a tokenizer hides something from the model?</summary>

`decode(encode(text)) == text`, for many different texts: with several blanks, new lines, rare words, signs of other alphabets.

</details>

<details>
<summary>What is lost when a text is cut at white space and put together with single blanks?</summary>

How many blanks there were, new lines and tabs. For code, where these mean something, that destroys the text.

</details>
