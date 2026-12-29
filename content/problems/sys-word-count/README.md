---
name: sys-word-count
title: A word that lies in two pieces (wc, piece by piece)
tags: [C, text, parallel]
difficulty: Beginner
---

## Statement

`wc` counts the lines, words and characters of a file. The file may be larger than the memory, so a program reads it in pieces. Where a piece ends, a word may be cut in two, and then it is counted twice.

There is a way that works for all pieces: describe each one by five values, and say how two such descriptions are joined.

```python
class Piece(NamedTuple):
    lines: int          # how many newlines
    words: int          # how many words, also those that are cut at an edge
    size: int           # how many bytes
    starts_word: bool   # the first byte belongs to a word
    ends_word: bool     # the last byte belongs to a word
```

A *word* is a run of bytes that are not white space, as long as possible. White space are six bytes: the blank, `\t`, `\n`, `\v`, `\f` and `\r`.

Write three functions.

- `describe(data)` returns the `Piece` for some bytes. Go through them once, and remember only whether the last byte was inside a word.
- `join(a, b)` returns the `Piece` of the bytes of `a` followed by those of `b`. It sees only the two descriptions.
- `wc(pieces)` returns `(lines, words, size)` for a list of bytes that belong together.

### Example

```python
a, b = describe(b"one two th"), describe(b"ree\nfour")
print(a)
print(b)
print(join(a, b))
print(wc([b"one two th", b"ree\nfour"]))
```

```text output
Piece(lines=0, words=3, size=10, starts_word=True, ends_word=True)
Piece(lines=1, words=2, size=8, starts_word=True, ends_word=True)
Piece(lines=1, words=4, size=18, starts_word=True, ends_word=True)
(1, 4, 18)
```

3 words and 2 words are 4 words here, because `th` and `ree` are one.

### Rules

- `Piece` is there already, in the starter.
- A piece may be empty. It has 0 lines, words and bytes, and its last two values are `False`. Joining it to another piece, on either side, changes nothing.
- The list of pieces may be empty too. Then the answer is `(0, 0, 0)`.
- A last line without a newline is not counted as a line. This is what `wc` does.

### Hints

<details>
<summary>Hint 1: when does a word begin?</summary>

At a byte that is not white space, if the byte before it was, or if there is none before it. So one has to remember a single yes or no.

</details>

<details>
<summary>Hint 2: when is the sum one too large?</summary>

The two counts of words can be added, but for one case. What do the last byte of `a` and the first byte of `b` have to be?

</details>

<details>
<summary>Hint 3: an empty piece in the middle of a word</summary>

`b"th"`, `b""`, `b"ree"`: what does `join` do if the middle one says "I do not end in a word"? How can you tell an empty piece from one that begins and ends with white space?

</details>

## Theory

### Joining in any order

Take three pieces $a$, $b$, $c$. Whether one joins $a$ and $b$ first, or $b$ and $c$, the result describes the same bytes, so it is the same:

$$\text{join}(\text{join}(a, b), c) = \text{join}(a, \text{join}(b, c))$$

There is also a neutral piece, the empty one. These two properties are all that is needed to share the work: eight threads describe an eighth of the file each, and the eight results are joined afterwards, in pairs, in pairs of pairs, and so on. No thread has to know what lies on the other side of its border.

This works for much more than words: for a sum, for a maximum, for a table of counts, and for every program that goes through its input with a fixed number of states.

## Explanation

The two borders are the reason why a description has five values and not three. Three numbers are enough for the answer, but not enough to go on from it. This is the usual step in making a computation parallel: one adds what a neighbor needs to know.

Without the case for the empty piece, `th`, nothing and `ree` give two words. An empty piece is not rare: the last part of a file that was cut into equal parts may be one.

`wc` itself reads its pieces one after the other, with a state that it carries along. That state is `ends_word`. It needs no `starts_word`, because it always knows what came before.

The difference between a line and a newline is a frequent surprise. `printf 'a\nb' | wc -l` prints 1.

## Afterwards

<details>
<summary>When are two counts of words one too many together?</summary>

When the first piece ends inside a word and the second one begins inside a word. The two halves were counted once each.

</details>

<details>
<summary>What must the operation that joins two results fulfill, so that the work can be shared?</summary>

It must not matter how the pieces are bracketed: join(join(a, b), c) is the same as join(a, join(b, c)). With a result for "nothing", empty shares are possible too.

</details>

<details>
<summary>What does wc -l count?</summary>

Newlines. A last line that has none is not counted.

</details>
