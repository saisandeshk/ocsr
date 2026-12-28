---
name: python-strings-comparison-bytes
title: Two ways to write é (Unicode and bytes)
tags: [python, strings, unicode]
difficulty: Intermediate
---

## Statement

A file called `café.txt` was copied from another computer, and the program does not find it, although the name on the screen is the same letter for letter. There are two ways to write é: as one sign, or as an `e` followed by a sign that puts an accent on the letter before it. For Python these are two different texts, with 4 and with 5 *code points*. In a file or on the network they become *bytes*, and there are even more of those: 5 and 6 in UTF-8.

Write two functions for texts that people have written.

- `same_text(a, b)` says whether two texts are the same for a reader. Both ways to write an accent count as equal, and so do capital and small letters, as in `"Straße"` and `"STRASSE"`.
- `cut(text, limit)` returns the longest beginning of `text` that takes at most `limit` bytes in UTF-8. Many databases and protocols have such a limit. No letter may be cut in half: neither inside its bytes, nor between a letter and the marks that belong to it.

### Example

```python
one, two = "caf\u00e9", "cafe\u0301"
print(one, two, one == two)
print(len(one), len(two), len(one.encode()), len(two.encode()))
print(same_text(one, two), same_text("Straße", "STRASSE"), same_text("cafe", one))
print([cut(one, n) for n in (3, 4, 5)])
print([len(cut(two, n)) for n in (3, 4, 5, 6)])
```

```text output
café café False
4 5 5 6
True True False
['caf', 'caf', 'café']
[3, 3, 3, 5]
```

### Rules

- An accent makes a difference: `"cafe"` and `"café"` are not the same.
- A mark is a code point for which `unicodedata.combining` is not 0. Several of them can follow a letter, and all go or stay together with it.
- `cut` returns the beginning as it stands in `text`, without writing any letter in the other way. A `limit` of 0 gives an empty text.

### Hints

<details>
<summary>Hint 1: one way for both</summary>

`unicodedata.normalize("NFD", text)` takes letters and accents apart, `"NFC"` puts them together where a single sign exists. It does not matter which one you take, as long as both texts go through it. For capital letters, look at the difference between `lower` and `casefold`.

</details>

<details>
<summary>Hint 2: inside the bytes</summary>

Cut the bytes at the limit and decode them again. If the last letter is broken, `decode` raises an error, but it takes an argument that says what to do with broken bytes.

</details>

<details>
<summary>Hint 3: the accent that was left behind</summary>

Look at the first code point that did *not* fit. If it is a mark, the letter before it has lost its accent, so it must go too. How far do you go back?

</details>

## Theory

### Three things that "length" can mean

| text | what a reader sees | code points | bytes in UTF-8 |
| --- | --- | --- | --- |
| `"cafe"` | 4 | 4 | 4 |
| `"café"`, one sign | 4 | 4 | 5 |
| `"café"`, with a mark | 4 | 5 | 6 |
| `"日本"` | 2 | 2 | 6 |

A code point is a number that Unicode has given to a sign: `ord("é")` is 233. A Python string is a row of these numbers, and `len` counts them. UTF-8 says how the numbers become bytes: one byte up to 127, and two to four for all others. The first byte says how many belong together, and all that follow begin with the bits `10`. So a program can see at any place whether it stands inside of a letter.

### Lower case is not enough

`"STRASSE".lower()` is `"strasse"`, and `"Straße".lower()` is `"straße"`: still different. `casefold` was made for comparing and not for showing. It turns `ß` into `ss`, and the two forms of the Greek small sigma into one.

## Explanation

`decode(errors="ignore")` leaves out what is broken. At a cut, only the last letter can be, so nothing else gets lost. Elsewhere `"ignore"` is dangerous, since it hides that a text was read in the wrong way.

Take the first normalization *before* `casefold`, and the second one after it, because folding may take letters apart again. For nearly every text one of them is enough. The Unicode standard describes the comparison in this order.

File systems disagree here. Some keep the name exactly as it was given, some change its form, and Git has a setting for it. If names come from different computers, bring them into one form when they come in. `NFC` is the usual one.

What a reader sees as one sign can be even longer. A family emoji consists of several emojis with an invisible joiner between them, and a flag of two letters. `cut` can still break those. The module `regex`, which is not part of Python, finds the borders with `\X`.

## Afterwards

<details>
<summary>Two texts look the same on the screen and are not equal. What could be the reason?</summary>

One has a letter with an accent as a single sign, the other as a letter with a mark behind it. `unicodedata.normalize` brings both into the same form. Invisible signs and different blanks are other reasons.

</details>

<details>
<summary>Why can you not cut a text by cutting its bytes?</summary>

In UTF-8 a letter can take up to four bytes. The cut may fall into the middle of one, and the rest cannot be decoded.

</details>

<details>
<summary>What does <code>casefold</code> do that <code>lower</code> does not?</summary>

It also makes letters equal that have no one-to-one small form, such as `ß` and `ss`. It is meant for comparing, not for showing.

</details>
