---
name: lm-bigram-counts
title: Which letter comes after which?
tags: [language-models, counting]
difficulty: Beginner
---

## Statement

The smallest language model knows one thing: after an `a`, how often does an `n` follow, how often a `z`? You can learn that from a list of names by counting, and with the counts you can invent new names.

A word also has a beginning and an end, and the model has to know about both: which letters like to come first, and when it is time to stop. One mark, `.`, stands for the two. The name `ava` is read as `.ava.` and has four pairs: `.a`, `av`, `va`, `a.`

Write `bigram_counts(words)`. It returns the tuple `(counts, itos)`:

- `itos`, "index to symbol", is a list with `.` in the first place and then every letter that appears in the words, once and sorted.
- `counts` is an array of whole numbers of the shape `(V, V)`, where $V$ is the length of `itos`. `counts[i, j]` says how often the symbol `itos[j]` came directly after `itos[i]`.

### Example

Two names. In row `a`, one `v` follows, and twice the name ends. Row `.` says that one name begins with `a` and one with `e`.

```python
counts, itos = bigram_counts(["ava", "eva"])
print(itos)
print(counts)
```

```text output
['.', 'a', 'e', 'v']
[[0 1 1 0]
 [2 0 0 1]
 [0 0 0 1]
 [0 2 0 0]]
```

### Rules

- The row is the first of the two symbols, the column the second.
- No pair goes from one word into the next. Between two words there is an end and a new beginning.
- The type of the counts is `np.int64`.

### Hints

<details>
<summary>Hint 1: the pairs of one word</summary>

Put the mark at both ends. How many pairs does a word of $n$ letters have then? `zip` of a sequence with itself, moved by one, gives you all of them.

</details>

<details>
<summary>Hint 2: from a letter to its place</summary>

`itos` leads from the number to the symbol. For counting you need the way back. `itos.index` finds it by looking through the whole list. What does it at once?

</details>

## Theory

### What the table says

Divide a row by its sum, and it says with which probability each symbol comes next. Row `v` above has its only entry under `a`: after a `v` there was always an `a`.

The table is all the model knows. It has no idea what came before the last letter. That is why the names that it invents look right in every pair of letters and wrong as a whole. Everything that comes later in language models, longer contexts, networks, attention, is about looking back further than this table does.

## Explanation

`dict` from symbol to number finds the place of a letter in one step. The mark at both ends takes care of beginnings and ends without a special case. The first row then holds the beginnings, and the first column the ends.

A list of 32,000 names has about 200,000 pairs, and the loop goes through them in a moment. For a large text, one would turn everything into an array of numbers first and add up with `np.add.at(counts, (first, second), 1)`. `counts[first, second] += 1` looks the same, but counts a pair that appears several times only once.

## Afterwards

<details>
<summary>What is the smallest language model, and what is it unable to know?</summary>

A table that says how often each symbol follows each other one. It knows nothing of what came before the last symbol.

</details>

<details>
<summary>Why does `counts[i, j] += 1` count wrong when `i` and `j` are arrays with repeated pairs?</summary>

NumPy reads all places first, adds 1 to each, and writes them back. A pair that is there three times is written three times with the same value. `np.add.at` adds every time.

</details>
