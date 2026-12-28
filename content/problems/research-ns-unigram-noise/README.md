---
name: research-ns-unigram-noise
title: Draw from a million words in two steps
tags: [word-vectors, sampling, algorithms]
difficulty: Advanced
---

## Statement

[Word2vec](lm-skip-gram-negative-sampling) needs random words, some twenty for every pair, billions in all. They are not drawn evenly. Common words come up more often than rare ones, but not as often as in the text: each count is raised to the power of $\frac34$ first. So one needs a way to draw from a given distribution over a million words, and it has to be fast.

There is one that takes two random numbers and two looks into a table, however many words there are. It is called the *alias method*. Think of $V$ boxes of the same size. Each box holds at most two words. It says which part of it belongs to the word with the number of the box, and which other word gets the rest.

```text
probabilities 0.5, 0.4 and 0.1 for three words: they own 1.5, 1.2 and 0.3 boxes

box 0   | 0 0 0 0 0 0 0 0 0 0 |   keep 1.0
box 1   | 1 1 1 1 1 0 0 0 0 0 |   keep 0.5, the rest belongs to word 0
box 2   | 2 2 2 1 1 1 1 1 1 1 |   keep 0.3, the rest belongs to word 1
```

To draw, choose a box evenly, then a height in it.

- `noise(counts, power=0.75)` returns the probabilities $(V,)$: the counts to the power, divided by their sum.
- `build_table(p)` returns two arrays $(V,)$. `keep[i]` is the share of box $i$ that belongs to word $i$, from 0 to 1, and `other[i]` is the word that gets the rest. Every word must own exactly $p_i \cdot V$ boxes in total.
- `draw(keep, other, rng, size)` returns `size` words. Use `rng.integers(V, size=size)` for the boxes, and then `rng.random(size)` for the heights. A height below `keep` of its box means the word of the box, and otherwise the other one.

### Example

Four words. After the table is built, 100,000 draws come close to the probabilities.

```python
p = noise(np.array([1000, 100, 10, 1]))
print(p.round(3))
keep, other = build_table(p)
words = draw(keep, other, np.random.default_rng(0), 100_000)
print((np.bincount(words, minlength=4) / 100_000).round(3))
```

```text output
[0.823 0.146 0.026 0.005]
[0.822 0.148 0.026 0.004]
```

### Rules

- All counts are above 0.
- There are many correct tables. The tests add up what each word owns, up to $10^{-9}$.
- Building takes one pass: a million words need a few seconds, not hours.
- `p` is not changed.

### Hints

<details>
<summary>Hint 1: poor and rich</summary>

A word that owns less than one box leaves room in its own box. A word that owns more has something to give away. What happens if you let one rich word fill up the box of one poor word?

</details>

<details>
<summary>Hint 2: two lists</summary>

Keep a list of the poor and one of the rich. Take one from each, close the box of the poor one, and see what the rich one has left. It may be poor now. In which list does it go?

</details>

<details>
<summary>Hint 3: the last ones</summary>

Because of rounding, a few words may be left in one of the lists at the end, with a share of nearly 1. Their boxes are full.

</details>

## Theory

### Why it always works

In total, the words own $V$ boxes, one for each. So as long as somebody owns less than one, somebody else owns more. Each step closes one box for good: that of the poor word, which is full now. What is left is the same problem with one word and one box fewer. After at most $V$ steps, all boxes are closed.

### Two steps, however many words

The usual way adds up the probabilities and searches a random number between 0 and 1 in the sums. A binary search over a million words takes 20 looks, spread all over the memory. Here it is two looks, both in the same place. The first word2vec program had another trick: a table with 100 million entries, in which every word stands as often as it should come up. That is one look, and 400 megabytes.

## Explanation

Why the power of $\frac34$? Without it, "the" would be a random word nearly every time, and the model would only learn to tell words from "the". Drawn evenly, the random words would be so rare that they are no challenge. The value in between was found by trying.

`np.random.Generator.choice` with `p` adds up and searches. It is the right tool for a few draws. If the same distribution is used a billion times, the table pays off.

The same table is used wherever a fixed distribution is sampled again and again: for tokens from an [n-gram model](lm-bigram-counts), for neighbors in a large graph, for particles in physics.

## Afterwards

<details>
<summary>How does the alias method draw from a distribution over a million words in constant time?</summary>

It cuts the probabilities into equal boxes with at most two words each. One random number chooses the box, a second one the word in it.

</details>

<details>
<summary>Why are the counts of words raised to the power of 3/4 before random words are drawn?</summary>

Common words would otherwise be drawn nearly always. The power gives rare ones a better chance, without making all equal.

</details>
