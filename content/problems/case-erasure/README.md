---
name: case-erasure
title: Any eight of twelve pieces are enough (erasure coding)
tags: [storage, reliability, algebra, system-design]
difficulty: Advanced
---

## Statement

Disks die. If one keeps three copies of everything, one may lose two of them, and pays for three times the space. With many petabytes this is a lot of money. There is a better way: cut the data into eight pieces, compute four more from them, and put the twelve on twelve machines. *Any* eight of them are enough to get the data back. Four may be lost, and it takes only one and a half times the space.

The idea is an old one: a polynomial of a degree less than $k$ is fixed by its values at any $k$ places. Take one byte of each of the $k$ pieces as the values at the places $0, 1, \dots, k - 1$. Then the values of the same polynomial at the places $k, \dots, n - 1$ are the additional pieces. If some are lost, any $k$ of the remaining values fix the polynomial again, and one can compute what is missing.

For this to work with bytes, one has to be able to calculate with the numbers 0 to 255 without ever leaving them or rounding. There is a way to do so. In it, both the sum *and* the difference of two bytes are `a ^ b`. The product is `times(a, b)`, and `inverse(a)` is the byte with `times(a, inverse(a)) == 1`. Both are given, and `times` also works with whole arrays. All the usual rules of calculation hold.

Write three functions.

- `encode(data, k, n)` returns a list of `n` pieces (`bytes`) of the same length. The first `k` are the data itself, cut into `k` parts. If the length cannot be divided by `k`, zeros are added at the end.
- `decode(pieces, k, length)` returns the data. `pieces` is a dictionary from the number of a piece to its content, with at least `k` entries, and `length` is the original length of the data.
- `loss(n, k, p)` returns the probability that the data is lost if each piece is lost with the probability `p`, independently of the others. That is the case if fewer than `k` pieces are left.

### Example

```python
data = b"Four of these twelve pieces may be lost."
pieces = encode(data, k=8, n=12)
print(pieces[0], pieces[7], pieces[8])
left = {i: pieces[i] for i in (1, 2, 4, 7, 8, 9, 10, 11)}
print(decode(left, 8, len(data)))
for n, k in ((3, 1), (12, 8)):
    print(f"{n / k:.1f} times the space, lost: {loss(n, k, 0.01):.1e}")
```

```text output
b'Four ' b'lost.' b'\x80v^\xd4\x89'
b'Four of these twelve pieces may be lost.'
3.0 times the space, lost: 1.0e-06
1.5 times the space, lost: 7.5e-08
```

Half of the original pieces are gone, and nothing is missing. It takes half the space of three copies, and a loss is still more than ten times less likely.

### Rules

- `1 <= k <= n <= 256`.
- If more than `k` pieces are there, it does not matter which ones are used. If fewer than `k` are there, `decode` raises a `ValueError`.
- Empty data becomes `n` empty pieces.
- The pieces can be large. So calculate with whole arrays and not byte by byte in Python.

### Hints

<details>
<summary>Hint 1: from k values to any other value</summary>

The value of a polynomial at the place $x$ is a sum over the known places $i$, each with its value times a factor. The factor of $i$ must be 1 if $x = i$, and 0 if $x$ is one of the other known places. How do you build such a factor from products? (Its name is Lagrange.)

</details>

<details>
<summary>Hint 2: one function for both directions</summary>

"The value at the place $x$, computed from these known pieces" is needed for encoding as well as for decoding.

</details>

<details>
<summary>Hint 3: bytes and arrays</summary>

`np.frombuffer(piece, np.uint8)` and `array.tobytes()` lead back and forth. The factors do not depend on the content, so they are single numbers for the whole piece.

</details>

## Theory

### Why any k values are enough

Let the values $y_i$ at $k$ different places $x_i$ be known. The polynomial

$$
P(x) = \sum_i y_i \prod_{j \ne i} \frac{x - x_j}{x_i - x_j}
$$

has a degree less than $k$. At the place $x_i$, the product of the term $i$ is 1, and all other terms contain the factor $x_i - x_i = 0$. So $P(x_i) = y_i$.

Is it the only one? If there were a second one, $Q$, then $P - Q$ would have a degree less than $k$ and be 0 at $k$ places. But a polynomial that is not 0 everywhere has at most as many zeros as its degree. So $P = Q$.

In both steps, one only adds, multiplies and divides. Nowhere is it needed that the numbers lie on a line or have a size. So it also holds for the 256 bytes, as long as each one except 0 has an inverse. With ordinary calculation modulo 256 this would be wrong: 2 has no inverse there.

## Explanation

The savings have a price, and it is paid when something breaks. If a copy is lost, one reads another copy. If one of twelve pieces is lost, one has to read *eight* pieces from eight machines in order to compute one. While a machine with 100 terabytes is being replaced, 800 terabytes go through the network. There are variants with additional pieces for small groups, which need fewer reads for the most frequent case, one lost piece.

Reading in normal operation is cheap, since the first $k$ pieces are the data itself. Changing is expensive, since each change concerns all additional pieces. So this method is used for things that are written once: photos, films, backups. For the small and quickly changing data beside them, one keeps copies.

The calculation of the probability is far too optimistic, as with every one of this kind. The twelve pieces must not lie in the same rack or behind the same power line, otherwise a single failure costs [several at once](risk-cut-sets). And what counts is not the probability that a disk dies, but that four *more* die before the first one is replaced. The quicker the repair, the smaller it is.

And a piece may be wrong without being gone. The method above fills gaps that one knows about. Therefore each piece has a [checksum](dbwal-torn-page). If it does not fit, the piece counts as lost.

The same algebra corrects scratches on a CD, reads a QR code with a coffee stain, and has brought back the pictures of the Voyager probes from the outer planets.

## Afterwards

<details>
<summary>How much space does a code with 8 data pieces and 4 additional ones need, and how many losses does it survive?</summary>

One and a half times the space, and any four pieces may be lost.

</details>

<details>
<summary>Why are any k of the n pieces enough?</summary>

The pieces are the values of a polynomial of a degree less than k at n places. Any k values fix this polynomial.

</details>

<details>
<summary>What is the drawback of erasure coding compared with copies?</summary>

For the repair of a single piece, k others have to be read, and each change concerns all additional pieces.

</details>
