---
name: seq-tokenization-whitespace-char
title: Three ways to cut up a text
tags: [language-models, tokenization]
difficulty: Beginner
---

## Statement

A model works with numbers, so a text has to be cut into pieces first, and each kind of piece gets a number. Where to cut is a choice, and everything after it depends on it. Try three.

- `whitespace_tokenize(text)` cuts at blanks, tabs and new lines, and drops them. `"to  be,\nor"` gives `["to", "be,", "or"]`.
- `char_tokenize(text)` makes a piece of every character, blanks too.
- `word_tokenize(text)` does what the tokenizers of real language models do before anything else. It cuts into runs of letters, runs of digits, and runs of other signs, and a run may take **one** blank in front of it along. What is left are runs of white space. Nothing is dropped: put behind each other, the pieces are the text again.

### Example

```python
text = "I paid $5 for it,  ok?"
print(whitespace_tokenize(text))
print(word_tokenize(text))
print("".join(word_tokenize(text)) == text)
```

```text output
['I', 'paid', '$5', 'for', 'it,', 'ok?']
['I', ' paid', ' $', '5', ' for', ' it', ',', ' ', ' ok', '?']
True
```

### Rules

- Letters are those of all alphabets: `é`, `ж` and `字` too. The underscore is a sign, not a letter.
- In `word_tokenize`, only a blank goes along with what follows it, not a tab or a new line. Of two blanks, the last goes along and the first is a piece of its own.
- An empty text gives an empty list.

### Hints

<details>
<summary>Hint 1: the first two</summary>

Python's strings have a method for the first one. It treats several blanks as one if you call it without an argument. For the second one, think of what `list` does with a string.

</details>

<details>
<summary>Hint 2: say what a piece is</summary>

`re.findall(pattern, text)` returns all pieces that fit a pattern, from left to right. Write one pattern for each kind and join them with `|`. ` ?` in front of one means "a blank, or none".

</details>

<details>
<summary>Hint 3: letters without a list of them</summary>

In a pattern, `\w` is a letter, a digit or `_`, and `\W` is anything else. `[^\W\d_]` reads: not something else, not a digit, not `_`. Which signs are left when letters, digits and white space are taken? And for a run of blanks in front of a word, `\s+(?!\S)` takes all of them but the last.

</details>

## Theory

### What each way costs

Cut into **characters**, a text needs few numbers, about a hundred for English, but the pieces are many, and one of them says little. The model has to learn first that `d`, `o`, `g` belong together.

Cut into **words**, the pieces say much, but there are endlessly many. `run`, `runs`, `Run` and `run,` get four numbers that have nothing to do with each other, and a word that was not in the training text has none.

Language models take the middle: pieces of words that appear often. How to find these is the subject of [byte pair encoding](seq-tokenization-bpe-single-merge). `word_tokenize` is the step before it. It makes sure that no piece reaches across two words or mixes letters with digits.

### Why the blank goes along

If blanks were pieces of their own, every second token of a text would be a blank. With the blank in front, `" for"` is one token, and it says that a new word begins. That is why language models sometimes write a word without a blank before it: `"for"` and `" for"` are two different tokens to them.

## Explanation

The order in a pattern matters, because `re` takes the first alternative that fits. Here the kinds exclude each other, except for the blank, which may begin any of them. `\s+(?!\S)` means white space that is not followed by something else. For two blanks before a word it gives back one of them, so that the word can take it. The last `\s+` catches what remains, such as a new line directly before a word.

`split(" ")` is not the same as `split()`. It cuts at every single blank and gives an empty piece between two of them.

This pattern is that of GPT-2, without its special treatment of `'s` and `'t`. To see whether a tokenizer loses something, join the pieces and compare. `whitespace_tokenize` fails that test, since it cannot know whether there was one blank or a new line.

## Afterwards

<details>
<summary>Why do language models not use whole words as tokens?</summary>

There are endlessly many. Words that were not in the training text would have no number, and `run` and `runs` would have nothing in common.

</details>

<details>
<summary>Why does the blank belong to the token behind it in most language models?</summary>

Otherwise every second token would be a blank. With it, one token says both the word and that a new one begins.

</details>
