---
name: storage-reed-solomon
title: Any six of nine pieces are enough (Reed-Solomon codes)
tags: [storage, error correction, finite fields]
difficulty: Mastery
---

## Statement

To survive the loss of two disks, one can keep three copies of everything, which takes three times the space. Large storage systems do something better. They cut a file into 6 pieces and compute 3 more. Any 6 of these 9 give the file back, whichever 3 are lost, and it takes 1.5 times the space. The same idea makes a scratched disc playable and a QR code readable with a stain on it. There, nobody even says which places are wrong.

The idea is a polynomial. Take the $k$ bytes at one position of the pieces as the values of a polynomial of degree less than $k$ at the places $0, 1, \dots, k-1$. Its values at $k, k+1, \dots$ are the additional bytes. Since $k$ values determine the polynomial, any $k$ of them give back the rest.

So that every number is a byte again, one computes in a field with 256 elements. A byte stands for a polynomial whose coefficients are its bits, 0 or 1. Adding and subtracting are both the XOR of the bits, `a ^ b`. For a product, one multiplies the polynomials, with coefficients modulo 2, and takes the remainder of the division by $x^8 + x^4 + x^3 + x^2 + 1$, which is `0x11D`.

Write four functions.

- `multiply(a, b)` returns the product of two integers from 0 to 255 in this field.
- `encode(data, extra)`: `data` has the shape `(k, size)`, one piece per row. It returns all `k + extra` pieces, `(k + extra, size)`. The first `k` are the data themselves.
- `rebuild(pieces, k)` returns the data, `(k, size)`. `pieces` is a dictionary from the numbers of the pieces that are left to their bytes, `(size,)`.
- `correct(word, k)`: `word` is one column of the encoded pieces, `(n,)`, in which at most `(n - k) // 2` bytes are wrong, and nobody knows which. It returns the right word, `(n,)`.

### Example

Nine disks, and every way to lose three of them. Then a line with 8 additional bytes and 4 mistakes.

```python
from itertools import combinations

data = np.frombuffer(b"any six of nine are enough", np.uint8)[:24].reshape(6, 4)
pieces = encode(data, 3)
saved = 0
for left in combinations(range(9), 6):
    saved += (rebuild({i: pieces[i] for i in left}, 6) == data).all()
print(saved, "of", len(list(combinations(range(9), 6))))

line = np.frombuffer(b"meet me at noon", np.uint8)
word = encode(line[:, None], 8)[:, 0]
word[[0, 5, 11, 12]] = list(b"bhmo")
print(bytes(word[:15]))
print(bytes(correct(word, 15)[:15]))
```

```text output
84 of 84
b'beet he at moon'
b'meet me at noon'
```

### Rules

- All arrays have the type `uint8`, those that you return too. There are at most 256 pieces.
- `pieces` in `rebuild` has at least `k` entries, in any order, and all are right. If there are more, they are not needed.
- `rebuild` and `encode` have to handle pieces with a million bytes in a moment, for `k` around 10. The given function `scale(c, x)` multiplies all bytes of an array with the number `c`, and uses your `multiply` for its table.
- `n` in `correct` is at most 64. The number of wrong bytes can also be 0.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a product, bit by bit</summary>

`a * b` is the sum of `a * 2^i` over the bits of `b`. Doubling is a shift to the left. If the result has a ninth bit, one XOR with `0x11D` brings it back below 256.

</details>

<details>
<summary>Hint 2: one function for `encode` and `rebuild`</summary>

Both ask for the same: given the values of the polynomial at $k$ places, what are its values at other places? Lagrange's formula answers this. At the place $x$, the value given at $x_j$ counts with the factor $\prod_{m \ne j} \frac{x - x_m}{x_j - x_m}$. This factor is a single byte, the same for the whole piece.

</details>

<details>
<summary>Hint 3: a polynomial that is 0 where the mistakes are</summary>

Let $P$ be the right polynomial, and $E$ one of degree $t = \lfloor (n-k)/2 \rfloor$ with $E(i) = 0$ at each wrong place $i$. With $Q = P \cdot E$, the equation $Q(i) = w_i E(i)$ holds at *every* place, at the wrong ones because both sides are 0. In the unknown coefficients of $Q$ and $E$, these are linear equations. Fix the highest coefficient of $E$ to 1, and `solve` does the rest. Which places can you trust afterwards?

</details>

## Theory

### Why k values are enough

Two polynomials of degree less than $k$ that agree at $k$ places are equal: their difference has a degree less than $k$ and $k$ zeros, and in a field only the zero polynomial has more zeros than its degree. So two different files lead to words of $n$ bytes that agree at $k - 1$ places at most, and differ in $n - k + 1$ or more.

If at most $t = \lfloor (n - k)/2 \rfloor$ bytes were changed, the right word is within $t$ changes. A second one within $t$ changes would differ from it in $2t \le n - k$ places at most, and that cannot be. So the right word is the only one that is so near, and one can find it in principle.

### Why the locator finds it

Take any solution $Q, E$ of the equations, with the highest coefficient of $E$ equal to 1. At each right place $i$ we have $Q(i) = P(i) E(i)$. There are at least $n - t$ of these, and $n - t \ge k + t$. The polynomial $Q - PE$ has a degree less than $k + t$, so it is the zero polynomial. Now look at a wrong place: $w_i E(i) = Q(i) = P(i) E(i)$ with $w_i \ne P(i)$, so $E(i) = 0$. Hence every place where $E$ is not 0 is right. $E$ has at most $t$ zeros, so there are at least $n - t \ge k$ such places, and `rebuild` can work with them.

## Explanation

Nothing in this needs real numbers. A field is enough, since the whole argument rests on polynomials having few zeros. If one computed modulo 256 instead, it would fail: there $16 \cdot 16 = 0$, and one could not divide by 16.

Repairing has a price that is not in the formula. If one disk of nine dies, its piece is computed from six others, so six times as many bytes go over the network as were lost. With copies it would be one time. So large systems use codes with a few pieces more, with which a single loss is repaired from a small group. And data that are read all the time are often still kept as copies.

Wrong bytes cost twice as much as missing ones: with 8 additional bytes you can fill 8 gaps, but correct only 4 mistakes. Disks help here. Each block has a checksum, so a damaged block is known to be damaged and counts as missing.

The method with the locator is by Berlekamp and Welch. CDs, QR codes and space probes use faster ones, whose work grows with $n^2$ instead of $n^3$. The table with 65,536 products is common in programs. Processors multiply 16 or 32 bytes at a time with small tables for each half of a byte.

## Afterwards

<details>
<summary>How can any k of n pieces be enough to rebuild a file?</summary>

The pieces are values of one polynomial of degree less than k at n places. Any k values determine this polynomial, and with it all others.

</details>

<details>
<summary>How many lost bytes, and how many wrong ones, can m additional bytes repair?</summary>

As many lost ones as there are additional bytes, m. If the places are not known, half as many.

</details>

<details>
<summary>What is the disadvantage compared to full copies?</summary>

To repair one lost piece, k others have to be read. With a copy, one is enough.

</details>
