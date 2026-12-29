---
name: field-of-bytes
title: Bytes that one can divide (the field with 256 elements)
tags: [fields, polynomials, bits]
difficulty: Advanced
---

## Statement

With the remainders modulo a prime number one can add, subtract, multiply and divide. Computers would like to do the same with bytes, but modulo 256 it fails: $2 \cdot 128$ is 0, and 2 has no reciprocal. There is another multiplication for bytes with which every byte except 0 has one. The encryption of nearly every web page is built on it, and so are the codes that repair a scratched disc.

Read the bits of a number as the coefficients of a polynomial: $19 = 10011_2$ is $x^4 + x + 1$. Coefficients are added modulo 2, so the sum of two polynomials is the exclusive or `a ^ b`. To multiply, one multiplies the polynomials and takes the remainder after a division by a fixed polynomial $m$. Write three functions. All polynomials are numbers of the type `int`.

- `times(a, b, m)` returns the product of `a` and `b`, reduced modulo `m`.
- `factor(m)` returns a polynomial of degree at least 1 that divides `m`, with a degree smaller than that of `m`. If there is none, it returns `None`, and `m` is called *irreducible*.
- `reciprocal(a, m)` returns the `b` with `times(a, b, m) == 1`, for an irreducible `m`.

### Example

The polynomial $x^8 + x^4 + x^3 + x + 1$ of the encryption standard AES. Then $x^8 + 1$, which has a factor.

```python
aes = 0b100011011
print(hex(times(0x57, 0x83, aes)), hex(reciprocal(0x53, aes)))
print(factor(aes), factor(0b100000001) is not None)
print(times(0b11, 0b11, 0b100000001), times(0b11, 0b11111111, 0b100000001))
```

```text output
0xc1 0xca
None True
5 0
```

### Rules

- `m` has a degree from 1 to 16. In `times` and `reciprocal`, the degrees of `a` and `b` are smaller than that of `m`, and so is that of the result.
- In `factor`, any factor is accepted that fulfills the conditions.
- `a` is not 0 in `reciprocal`.
- A thousand calls of `reciprocal` with a polynomial of degree 16 take less than a second. Trying out all 65,535 candidates is too slow.

### Hints

<details>
<summary>Hint 1: one step at a time</summary>

Multiplying by $x$ moves all bits one place to the left. If the result has the degree of $m$, how do you get rid of the highest bit? Build the whole product from such steps.

</details>

<details>
<summary>Hint 2: how far do you have to look for a factor?</summary>

As with whole numbers: if $m = f \cdot g$, one of the two has at most half of the degree. For each candidate you need the remainder of $m$.

</details>

<details>
<summary>Hint 3: the reciprocal</summary>

Either with the algorithm of Euclid for polynomials, or with the size of the group: there are $2^d - 1$ polynomials that are not 0. So what is $a$ to the power of $2^d - 1$?

</details>

## Theory

### Why irreducible is enough

Let $m$ be irreducible of the degree $d$, and let $a \ne 0$ have a smaller degree. Look at all products $a \cdot b$ modulo $m$, for all $2^d$ polynomials $b$ of degree less than $d$. If two of them were equal, $a \cdot b = a \cdot b'$, then $m$ would divide $a \cdot (b - b')$. Polynomials have a unique factorization as whole numbers do, so the irreducible $m$ would have to divide $a$ or $b - b'$. Both have a smaller degree, so $b - b' = 0$.

The $2^d$ products are therefore all different, and one of them is 1. That is the reciprocal. All other laws carry over from the polynomials, and the result is a *field* with $2^d$ elements.

If $m = f \cdot g$ has a factor, then $f \cdot g$ is 0 modulo $m$, though neither of them is 0. Then $f$ has no reciprocal: from $f \cdot h = 1$ would follow $g = g \cdot f \cdot h = 0$.

### The reciprocal as a power

The elements except 0 form a group with $2^d - 1$ elements. By [Lagrange's theorem](group-shuffles), $a^{2^d - 1} = 1$. Written as $a \cdot a^{2^d - 2} = 1$, this says that $a^{2^d-2}$ is the reciprocal. With repeated squaring that is about $2d$ multiplications.

## Explanation

The first line of the example is known: the description of AES computes $\{57\} \cdot \{83\} = \{c1\}$ as its example. In the third line, $(x + 1)^2 = x^2 + 1$, as the middle term $2x$ is 0 modulo 2. And with $m = x^8 + 1$, the product of 3 and 255 is 0, so 3 cannot have a reciprocal there.

How many irreducible polynomials of degree 8 are there? Thirty, and each of them gives a field with 256 elements. They all are [the same field in disguise](group-same-in-disguise). For each power of a prime number there is exactly one field of this size, and for all other sizes, such as 6 or 10, there is none.

Addition is fast here, an exclusive or without carries. This is why the method is used in hardware, and processors have an instruction of their own for the multiplication.

## Afterwards

<details>
<summary>Why do bytes with multiplication modulo 256 not form a field?</summary>

2 times 128 is 0 modulo 256, and so 2 has no reciprocal. No even number has one.

</details>

<details>
<summary>How is a byte multiplied in the field with 256 elements?</summary>

The bits are the coefficients of a polynomial. Multiply the polynomials with coefficients modulo 2, and take the remainder by an irreducible polynomial of degree 8.

</details>

<details>
<summary>For which sizes is there a finite field?</summary>

For the powers of prime numbers, and for each of them there is only one, up to the names of the elements.

</details>
