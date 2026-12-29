---
name: code-seven-bits
title: Seven bits that repair themselves (the Hamming code)
tags: [groups, codes, bits]
difficulty: Intermediate
---

## Statement

A bit in memory flips, hit by a particle from space. If you store every bit three times, you can repair it, but you pay with three times the memory. There is a better way: 4 bits of data and 3 check bits make 7 bits, and whichever single one of the seven flips, one can say which and flip it back.

Number the places of a word $1, 2, \dots, n$ with $n = 2^r - 1$. The *syndrome* of the word is the bitwise exclusive or of the numbers of all places where the word has a 1. A word belongs to the *code* if its syndrome is 0. The places $1, 2, 4, 8, \dots$ hold the check bits, all others the data. Write four functions. All words are lists of zeros and ones.

- `syndrome(word)` returns the syndrome as a number.
- `encode(data)` returns the word of the code that has the data at the places which are no power of two, in order.
- `repair(word)` returns the word of the code that differs from the given word in at most one place.
- `read(word)` returns the data of a word in which at most one bit has flipped.

### Example

Four bits of data. Then the bit at place 6 flips. The syndrome names the place.

```python
word = encode([1, 0, 1, 1])
print(word, syndrome(word))
damaged = word[:5] + [1 - word[5]] + word[6:]
print(damaged, syndrome(damaged))
print(repair(damaged) == word, read(damaged))
print(len(encode([1] * 57)))
```

```text output
[0, 1, 1, 0, 0, 1, 1] 0
[0, 1, 1, 0, 0, 0, 1] 6
True [1, 0, 1, 1]
63
```

### Rules

- The data has $2^r - r - 1$ bits for some $r \ge 2$: 1, 4, 11, 26, 57, 120 and so on. The word then has $2^r - 1$ bits.
- `word[0]` is the bit at place 1.
- `repair` works for every list of $2^r - 1$ bits, also for those that did not come from a word with one flipped bit.
- The functions return new lists and leave their arguments as they are.

### Hints

<details>
<summary>Hint 1: what a flip does</summary>

What happens to the exclusive or of all places with a 1, if the bit at place 6 changes? Does it matter whether it changes from 0 to 1 or from 1 to 0?

</details>

<details>
<summary>Hint 2: the check bits</summary>

Put the data in, with zeros at the places 1, 2, 4, 8. Look at the syndrome of this word in binary. Which check bits do you have to set, to bring it to 0?

</details>

## Theory

### The syndrome names the place

Let the syndrome of a word be $s$. Flipping the bit at place $i$ adds $i$ to the exclusive or, or takes it away, and both are the same operation. So the new syndrome is $s \oplus i$. A word of the code has $s = 0$, and after one flip the syndrome is $i$: the number of the place itself.

Two different words of the code differ in at least 3 places. If they differed only at $i$, then $i = 0$, and if they differed only at $i$ and $j$, then $i \oplus j = 0$, so $i = j$. Neither is possible.

### Eight kinds of words

The $2^n$ words form a group, if one adds them bit by bit modulo 2, and the code is a smaller group $C$ inside. The syndrome respects the addition: the syndrome of a sum is the exclusive or of the two syndromes. Two words have the same syndrome if and only if their difference lies in $C$, that is, if they lie in the same coset of $C$.

So all words fall into $2^r$ cosets, one for each syndrome. These cosets are the elements of the *quotient group*. To compute with them means to forget the message and to keep only the damage. For $r = 3$ there are 8 of them, and there are 8 things that can have happened: nothing, or a flip at one of 7 places. Every coset contains exactly one of these.

Therefore every word whatsoever is at most one flip away from exactly one word of the code. The $2^k$ words of the code with their $n$ neighbors fill the whole space without a gap: $2^k (n + 1) = 2^{n-r} \cdot 2^r = 2^n$. Such a code is called *perfect*.

## Explanation

For `encode`, the check bits come from the syndrome: a check bit at place $2^j$ changes only the bit $j$ of the syndrome. So the binary digits of the syndrome say exactly which check bits have to be set.

The price for safety goes down with the length. With 7 bits, 3 of them are checks, with 127 bits only 7. But the longer the word, the more likely it is that two bits flip in it, and then `repair` goes wrong: the syndrome is $i \oplus j$, and a third place is flipped. Memory for servers therefore uses one more bit, the sum of all others, so that two flips are at least noticed.

Richard Hamming found the code around 1950 at Bell Labs, annoyed by a machine that stopped at every error over the weekend, when nobody was there to start it again.

## Afterwards

<details>
<summary>How does a Hamming code find the flipped bit?</summary>

The exclusive or of the numbers of all places with a 1 is zero for a word of the code. After one flip, it is the number of the flipped place.

</details>

<details>
<summary>What happens if two bits flip?</summary>

The syndrome is not zero, so the damage is noticed, but it points to a third place. The repaired word is a wrong word of the code.

</details>

<details>
<summary>What do the cosets of the code stand for?</summary>

Each coset is one kind of damage: no flip, or a flip at one given place. All words in it have the same syndrome.

</details>
