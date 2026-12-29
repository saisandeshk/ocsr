---
name: code-reed-solomon
title: Some letters are wrong, and nobody knows which (Reed-Solomon codes)
tags: [error correction, finite fields, linear algebra]
difficulty: Mastery
---

## Statement

A disc has a scratch, a QR code has a coffee stain, and the signal of a space probe is noise in places. The bytes are all there, and some of them are wrong. If one [knew which](case-erasure), one could leave them out and compute them from the others. Here nobody says so, and it is still possible.

The text has $k$ bytes. They are the values of a polynomial $P$ of degree less than $k$ at the places $0, 1, \dots, k - 1$, and its values at $k, \dots, n-1$ are sent along. The *word* has $n$ bytes, and at most $t = \lfloor (n - k) / 2 \rfloor$ of them arrive changed.

For every number to be a byte again, one computes in a field with 256 elements. A byte stands for a polynomial whose coefficients are its bits. Sum and difference are both `a ^ b`. For the product, multiply the two polynomials with coefficients modulo 2, and take the remainder of the division by $x^8 + x^4 + x^3 + x^2 + 1$, which is `0x11D`. Every byte except 0 has an inverse, and all the usual rules hold.

Write three functions.

- `multiply(a, b)` returns the product of two integers from 0 to 255 in this field.
- `solve(A, b)` returns a list `x` with $Ax = b$ in this field, or `None` if there is none. `A` is a list of rows, `b` a list, and all numbers are integers from 0 to 255.
- `correct(word, k)` returns the text, `bytes` of length `k`. `word` is a `bytes` object of length `n`.

Two functions are given. `encode(text, extra)` returns the word for a text, and `rebuild(known, k)` returns the text from a dictionary with at least `k` places and their right bytes.

### Example

First four wrong letters. Then a scratch that destroys 20 bytes in a row. No single word could stand that, so the text is dealt out to four words like cards, and each of them loses five bytes.

```python
word = bytearray(encode(b"meet me at noon", 8))
word[0], word[5], word[11], word[12] = b"bhmo"
print(bytes(word[:15]), correct(bytes(word), 15))

text = b"Shall I compare thee to a summer's day? Thou art more lovely"
words = [encode(text[i::4], 10) for i in range(4)]
disc = bytearray(b for column in zip(*words) for b in column)
disc[20:40] = b"#" * 20
print(bytes(disc[:60]))
saved = [correct(bytes(disc[i::4]), 15) for i in range(4)]
print(bytes(b for column in zip(*saved) for b in column))
```

```text output
b'beet he at moon' b'meet me at noon'
b'Shall I compare thee####################Thou art more lovely'
b"Shall I compare thee to a summer's day? Thou art more lovely"
```

### Rules

- `A` has at least one row and one column, and there can be more rows than columns or fewer. If there are several solutions, any of them is right. `solve` does not change its arguments.
- In `correct`, `1 <= k <= n <= 40`. The additional bytes can be wrong as well as those of the text. There can also be fewer than `t` mistakes, or none.
- If no word of a text differs from `word` at `t` places or fewer, raise a `ValueError`.

### Hints

<details>
<summary>Hint 1: a product, bit by bit</summary>

`a * b` is the sum of `a * 2^i` over the bits of `b`. Doubling is a shift to the left. If the result has a ninth bit, one XOR with `0x11D` brings it back below 256.

</details>

<details>
<summary>Hint 2: elimination needs nothing but a field</summary>

It goes as with fractions: find a row with a number that is not 0 in this column, multiply the row with the inverse of this number, and subtract multiples of it from all other rows. The inverse of `a` is $a^{254}$, or one tries all 255 numbers. An unknown whose column has no such row is free, and 0 will do. When does a row at the end say that there is no solution?

</details>

<details>
<summary>Hint 3: a polynomial that is 0 where the mistakes are</summary>

Let $E$ be a polynomial of degree $t$ with $E(i) = 0$ at each wrong place $i$, and let $Q = P \cdot E$. Then $Q(i) = w_i\, E(i)$ holds at *every* place: at the right ones because $w_i = P(i)$, and at the wrong ones because both sides are 0. In the unknown coefficients of $Q$ and $E$ these are $n$ linear equations. Fix the highest coefficient of $E$ to 1. How many unknowns are left? And which places can you trust afterwards?

</details>

## Theory

### Why there is only one text

Two different polynomials of degree less than $k$ agree at $k - 1$ places at most, since their difference has no more zeros than that. So the words of two different texts differ at $n - k + 1$ places or more.

If at most $t$ bytes were changed, the right word is within $t$ changes of what arrived. A second one within $t$ changes would differ from it at $2t \le n - k$ places at most, and that cannot be. So the right word is the only one that is so near. It remains to find it without trying all of them.

### Why the locator finds it

Take any solution $Q, E$ of the equations, where $E$ has degree $t$ and $Q$ a degree less than $k + t$. At each right place $i$ we have $Q(i) = P(i) E(i)$, and there are at least $n - t \ge k + t$ of these. The polynomial $Q - PE$ has a degree less than $k + t$ and that many zeros, so it is 0 everywhere. Now look at a wrong place: $w_i E(i) = Q(i) = P(i) E(i)$ with $w_i \ne P(i)$, and so $E(i) = 0$. Every place where $E$ is not 0 is therefore right. $E$ has at most $t$ zeros, so there are at least $k + t$ such places, and $k$ of them are enough for `rebuild`.

If there are fewer mistakes than $t$, the equations have several solutions. The argument holds for each of them.

## Explanation

Wrong bytes cost twice as much as missing ones. With 8 additional bytes you can fill 8 gaps, but correct only 4 mistakes. That is why storage systems keep a checksum with each block: a damaged block is then known to be damaged, and counts as missing.

If more than $t$ bytes are wrong, the equations may have no solution, or one that leads to a word farther away than $t$. Then one knows at least that something is wrong. With bad luck, the damaged word is close to that of another text, and one gets this other text without a warning.

Dealing out the text to several words is called *interleaving*. A CD does it with two layers of such codes and can repair a scratch of about 2.5 millimeters completely.

The method with the locator is by Berlekamp and Welch. It solves $n$ linear equations, which takes about $n^3$ steps. Devices use faster ones, whose work grows with $n^2$. They work out from a few sums, the *syndromes*, where the mistakes are, and if all sums are 0, there is nothing to do.

Linear algebra over a field with 256 elements has one great advantage over the usual one: nothing is ever rounded, so a number is 0 or it is not. There is no need to look for the largest number in the column.

## Afterwards

<details>
<summary>How many lost bytes, and how many wrong ones, can m additional bytes repair?</summary>

As many lost ones as there are additional bytes, m. If nobody knows which bytes are wrong, half as many.

</details>

<details>
<summary>How can one find the wrong places in a word of a Reed-Solomon code?</summary>

With an unknown polynomial that is 0 there. Its product with the polynomial of the text turns the search into linear equations.

</details>

<details>
<summary>What is interleaving good for?</summary>

Damage often comes in one piece. If neighboring bytes belong to different words, each word gets only a few mistakes, as many as it can correct.

</details>
