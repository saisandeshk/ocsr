---
name: research-ns-subsample
title: '"The" says nothing about its neighbors'
tags: [word-vectors, data, probability]
difficulty: Beginner
---

## Statement

In a text of a billion words, "the" stands fifty million times. That "river" stands near "bank" is worth learning. That it stands near "the" says nothing, because everything does. So before [word2vec](lm-skip-gram-negative-sampling) makes its pairs, it throws most of the common words out of the text, at random. A word that makes up the share $f$ of the text stays with the probability

$$\min\left(1,\; \sqrt{\frac{t}{f}}\right)$$

Words with a share below the threshold $t$ always stay.

- `keep_probability(counts, t)` returns this probability for each word, $(V,)$. `counts` says how often each word stands in the text.
- `thin_out(token_ids, keep, rng)` goes through a text and returns what is left of it, in the same order. For each token, draw a number with `rng.random(len(token_ids))`. The token stays if its number is below the probability of its word.
- `share_afterwards(counts, t)` returns the share of each word in the text that is left, on average: the expected number of times that it stays, divided by the sum of these numbers over all words.

### Example

A small dictionary. Before, nine of ten words are "the" and "of". Afterwards, "heron" has eighteen times its share.

```python
words = ["the", "of", "river", "bank", "heron"]
counts = np.array([60_000, 30_000, 6000, 3950, 50])
print(keep_probability(counts, 1e-3).round(2))
for share in (counts / counts.sum(), share_afterwards(counts, 1e-3)):
    print("  ".join(f"{w} {s:.4f}" for w, s in zip(words, share)))
text = np.array([0, 4, 1, 0, 2, 0, 3])
print(thin_out(text, keep_probability(counts, 1e-3), np.random.default_rng(3)))
```

```text output
[0.04 0.06 0.13 0.16 1.  ]
the 0.6000  of 0.3000  river 0.0600  bank 0.0395  heron 0.0005
the 0.4347  of 0.3074  river 0.1375  bank 0.1115  heron 0.0089
[4 2]
```

### Rules

- Words with a count of 0 may occur in `counts`. Their probability to stay is 1, and no warning appears.
- `counts` and `token_ids` are not changed.

### Hints

<details>
<summary>Hint 1: division by nothing</summary>

$\sqrt{t / f}$ needs an $f$ above 0. For a word that never occurs, what happens if you use $\max(f, t)$ in place of $f$? And what does this do to the $\min$ in the formula?

</details>

<details>
<summary>Hint 2: a mask for the text</summary>

`keep[token_ids]` gives each token of the text the probability of its word. Compared with the random numbers, that is a mask, and `text[mask]` keeps the order.

</details>

## Theory

### How much is left of a word

A word with the share $f$ above $t$ keeps $f \cdot \sqrt{t/f} = \sqrt{t f}$ of the text. So a word that is 100 times as common as another one is only 10 times as common afterwards. The order of the words stays, and the distances shrink.

With $t = 10^{-5}$ and a real text, more than half of all tokens go. That alone makes the training twice as fast.

### A wider view

The words are taken out *before* the pairs are made. So the neighbors move closer together. In "the heron stood in the water", a window of one word sees "heron" and "stood". If "the" and "in" are gone, "stood" and "water" are neighbors. The window reaches further where the text says little.

## Explanation

The probability depends on the share and not on the count, so the same $t$ can be used for texts of any length.

Large language models do not do this. They have to write "the" in the right places, so they must see it as often as it comes. For vectors that stand for the meaning of words, it is only in the way.

The related trick on the other side is to change how often a word is drawn as a [random word](research-ns-unigram-noise). Both work against the same thing: a few dozen words make up half of any text.

## Afterwards

<details>
<summary>Why does word2vec throw out most of the common words?</summary>

They stand near everything, so pairs with them say nothing about a word. Without them, the training is faster and rare words count more.

</details>

<details>
<summary>What happens to the window when words are thrown out before the pairs are made?</summary>

It reaches further in the original text, since the words that are left move together.

</details>
