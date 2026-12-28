---
name: python-strings-immutability
title: Black out two names, and hit the wrong letters (strings do not change)
tags: [python, strings]
difficulty: Intermediate
---

## Statement

Before a report goes out, the names in it have to be replaced. A tool has found them and gives their positions: from letter 0 to letter 4, from letter 9 to letter 12. A string cannot be changed, so each replacement makes a new one. And here is the trap: if the first name is replaced by something longer, everything behind it moves, and the second pair of positions points at the wrong letters.

Write `replace_spans(text, changes)`. Each change is a tuple `(start, stop, new)`: the letters `text[start:stop]` are replaced by the text `new`. All positions belong to the text *as it was passed in*. Return the new text.

### Example

The loop takes the changes one after the other from the front, as one would write it first.

```python
text = "Anna and Bob met Anna."
changes = [(0, 4, "[person 1]"), (9, 12, "[person 2]"), (17, 21, "[person 1]")]
wrong = text
for start, stop, new in changes:
    wrong = wrong[:start] + new + wrong[stop:]
print(wrong)
print(replace_spans(text, changes))
print(replace_spans("abcd", [(2, 2, "-"), (0, 1, "")]))
```

```text output
[person 1[person [person 1] Bob met Anna.
[person 1] and [person 2] met [person 1].
b-cd
```

### Rules

- The changes come in any order. The list is not changed.
- `start` and `stop` lie between 0 and `len(text)`, and `start <= stop`. If they are equal, `new` is put in at this place and nothing goes. No two changes have the same `start`.
- Two changes may touch: `(0, 2, …)` and `(2, 5, …)` are fine. If two overlap, so that a letter lies in both, raise a `ValueError`.
- A text can have two million letters and 40,000 changes. It has to be done without a new copy of the whole text for each change.

### Hints

<details>
<summary>Hint 1: which positions stay right?</summary>

A replacement moves everything behind it, and nothing before it. If you must do it one by one, in which order do the other positions stay right?

</details>

<details>
<summary>Hint 2: no copies</summary>

You need not change anything. The new text consists of pieces: a part of the old text, a new piece, the next part of the old text, and so on. Walk through the changes from the front, remember up to where you have used the old text, collect the pieces in a list, and put them together once at the end.

</details>

## Theory

### What it costs to add to a text

A text that cannot be changed has to be written anew for each addition. Put $n$ pieces of $k$ letters together with `+`, one after the other, and step $i$ writes $i \cdot k$ letters:

$$k + 2k + 3k + \dots + nk = k\,\frac{n(n+1)}{2}$$

For 10,000 pieces of 100 letters, that is 5 billion letters for a text of a million. `"".join(pieces)` looks at all lengths first, takes memory once, and writes each letter once: 5,000 times less.

CPython can sometimes extend a text in place if no other name points at it. So `text += piece` is often faster than the formula says. In `wrong[:start] + new + wrong[stop:]` it cannot help.

## Explanation

From the back to the front is the shortest way that is right. Each change moves only what has been dealt with already. But every step still copies the whole text, and with 40,000 changes in two million letters that is 80 billion letters.

With pieces, the question of moving positions does not even come up: all slices are taken from the *old* text, and it never changes. This is the good side of values that cannot change. Nobody can move the text under your feet while you work with positions in it.

The check for overlaps comes for free. In sorted order, a change overlaps an earlier one exactly if it starts before the place up to which the old text has been used.

Editors, `re.sub` and tools that rewrite programs work in this way: first collect all changes against one version, then apply them together.

## Afterwards

<details>
<summary>You have three positions in a text and replace the first part. Which positions are wrong now?</summary>

All behind it, if the new part has another length. So replace from the back to the front, or build the new text from pieces of the old one.

</details>

<details>
<summary>Why is <code>"".join(pieces)</code> faster than adding the pieces one by one?</summary>

Each `+` makes a new text and copies all that was there. With $n$ pieces that is on the order of $n^2$ copied pieces. `join` copies each one once.

</details>
