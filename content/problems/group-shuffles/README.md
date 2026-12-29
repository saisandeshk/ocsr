---
name: group-shuffles
title: Eight perfect shuffles, and the deck is as before (orders and Lagrange's theorem)
tags: [groups, permutations, number theory]
difficulty: Intermediate
---

## Statement

A good magician can cut a deck of 52 cards into two halves and let them fall together card by card, left, right, left, right. Do this eight times without a mistake, and all cards are back in their old order. With 54 cards one would need 52 times. The numbers come from the theory of groups, and so does a law that no shuffle can break.

A shuffle of $n$ cards is a tuple `p` of the numbers $0, \dots, n - 1$: the card that lies at place $i$ afterwards was at place `p[i]` before. Write four functions.

- `then(p, q)` returns the shuffle "first `p`, then `q`".
- `order(p)` returns how often one has to repeat `p` until all cards are back.
- `group(shuffles)` returns the set of all shuffles that one can make by doing the given ones in any order, as often as one likes.
- `cosets(whole, part)` gets a group and a smaller group inside of it. It returns a list of sets: for each shuffle `g` of the whole, the set of all `then(h, g)` with `h` in the part. Each set is listed once.

### Example

The perfect shuffle in which the top card stays on top, for 8 cards and for 52. Then all that can be done with 8 cards by this shuffle and the other perfect one.

```python
def perfect(n):
    return tuple(i // 2 + (n // 2 if i % 2 else 0) for i in range(n))
print(perfect(8), order(perfect(8)), order(perfect(52)), order(perfect(54)))
other = (4, 0, 5, 1, 6, 2, 7, 3)
whole, part = group([perfect(8), other]), group([perfect(8)])
print(len(whole), len(part), [len(c) for c in cosets(whole, part)])
```

```text output
(0, 4, 1, 5, 2, 6, 3, 7) 3 8 52
24 3 [3, 3, 3, 3, 3, 3, 3, 3]
```

### Rules

- `order` has to work for shuffles that need hundreds of millions of repetitions. The order of the shuffle that changes nothing is 1.
- `group` returns a set of tuples, and the shuffle that changes nothing is always in it. In the tests a group has at most 1000 elements. The list of shuffles is not empty.
- `cosets` returns a list of sets or frozensets, in any order.

### Hints

<details>
<summary>Hint 1: the way of one card</summary>

Follow a single card through many repetitions. It runs through a circle of places and comes back. When are two cards with circles of the lengths 4 and 6 back at the same time?

</details>

<details>
<summary>Hint 2: all that can be reached</summary>

This is a search in a graph. Start with the shuffle that changes nothing, and do each given shuffle after each one that you have found, until nothing new appears.

</details>

## Theory

### The order is a least common multiple

Repeating $p$ moves each card around a cycle of places. A card in a cycle of the length $k$ is back after $k, 2k, 3k, \dots$ repetitions. So all are back for the first time after the least common multiple of all cycle lengths. With cycles of the lengths 2, 3, 5, 7, 11 one needs only 28 cards for an order of 2310.

In the perfect shuffle of 52 cards, the card at place $j$ moves to place $2j$ modulo 51. After $k$ shuffles it is at $2^k j$. All are back as soon as $2^k$ leaves the remainder 1 when divided by 51, and $2^8 = 256 = 5 \cdot 51 + 1$.

### Lagrange's theorem

Let $H$ be a group inside of a finite group $G$. For $g$ in $G$, let $Hg$ be the set of all products $hg$.

- Each $Hg$ has as many elements as $H$: from $hg = h'g$ follows $h = h'$, if one multiplies by the inverse of $g$.
- Two of these sets are equal or have nothing in common. If $hg = h'g'$, then $g' = h'^{-1} h\, g$ lies in $Hg$, and so do all $h''g'$.
- Every $g$ lies in one of them, namely in $Hg$.

So $G$ is cut into pieces of the same size, and $|H|$ divides $|G|$. In particular the order of each element divides the size of the group, because its powers form a group inside.

## Explanation

The two perfect shuffles of 8 cards generate a group with 24 elements, out of the $8! = 40{,}320$ possible orders of the cards. The smaller group has 3 elements, and there are 8 cosets with 3 elements each.

`group` needs no inverses. In a finite group, the inverse of $p$ is one of its powers, and appears by itself.

Lagrange's theorem is a strong filter. If a group has 24 elements, no shuffle in it can have the order 5 or 7. In number theory it gives Fermat's theorem: the numbers $1, \dots, p - 1$ form a group modulo a prime $p$ with $p - 1$ elements, so $a^{p-1}$ leaves the remainder 1.

Persi Diaconis, a magician who became a mathematician, described with Ron Graham and William Kantor in 1983 which groups the two perfect shuffles generate for every number of cards. Real shuffles are not perfect, and that is what makes them useful: about seven of them mix a deck well.

## Afterwards

<details>
<summary>What does Lagrange's theorem say?</summary>

The size of a group inside a finite group divides the size of the whole.

</details>

<details>
<summary>How do you find the order of a permutation?</summary>

It is the least common multiple of the lengths of its cycles.

</details>

<details>
<summary>Can a group with 100 elements contain an element of the order 8?</summary>

No. The order has to divide 100, and 8 does not.

</details>
