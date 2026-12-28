---
name: research-w2v-skipgram-pairs
title: Word vectors from counting alone
tags: [word-vectors, statistics]
difficulty: Intermediate
---

## Statement

"You shall know a word by the company it keeps." [Word2vec](lm-skip-gram-negative-sampling) trains a small network on this idea. One can also take it at its word and count: how often does each word stand near each other word? The row of such a table is a vector for a word, and two words with similar rows are used in similar ways.

Raw counts have a flaw. "The" stands near everything, so it fills every row and says nothing. What counts is how much *more often* than by chance two words meet.

- `neighbor_counts(token_ids, window, vocab)` returns a table $C$ with the shape $(V, V)$. $C_{ij}$ says how many times word $j$ stands at most `window` places before or after word $i$ in the text. A position is not a neighbor of itself.
- `ppmi(counts)` turns it into the *positive pointwise mutual information*. With $S$ as the sum of the whole table, $R_i$ as the sum of row $i$ and $K_j$ as that of column $j$,

$$M_{ij} = \max\left(0,\; \ln \frac{C_{ij} \cdot S}{R_i \cdot K_j}\right)$$

  Where $C_{ij}$ is 0, the entry is 0 too.

### Example

Eight short sentences about two animals. *Cat* and *dog* never stand next to each other, and their rows are alike. *Cat* and *eats* often meet, and their rows are not.

```python
text = "the cat eats . the dog eats . a cat sleeps . a dog sleeps . "
text += "the cat drinks milk . the dog drinks water . a cat runs . a dog runs ."
words = sorted(set(text.split()))
ids = np.array([words.index(w) for w in text.split()])
M = ppmi(neighbor_counts(ids, window=1, vocab=len(words)))
unit = M / np.linalg.norm(M, axis=1, keepdims=True)
for a, b in (("cat", "dog"), ("milk", "water"), ("cat", "eats"), ("the", "a")):
    print(f"{a:5} {b:5} {unit[words.index(a)] @ unit[words.index(b)]:.2f}")
```

```text output
cat   dog   1.00
milk  water 1.00
cat   eats  0.00
the   a     0.98
```

### Rules

- `token_ids` holds whole numbers from 0 to `vocab` $- 1$. Some of them may never occur: their rows and columns are 0 everywhere, without a warning.
- `window` is at least 1 and can be larger than the text.
- Both results hold floats.
- A text of 100,000 words with a window of 5 takes less than a second.

### Hints

<details>
<summary>Hint 1: all pairs of one distance</summary>

The pairs with the distance $d$ are `token_ids[:-d]` and `token_ids[d:]`, side by side. Go through the distances and not through the words.

</details>

<details>
<summary>Hint 2: the same place several times</summary>

`table[a, b] += 1` with arrays `a` and `b` adds only 1 where a pair occurs several times. `np.add.at(table, (a, b), 1)` adds as often as it occurs.

</details>

<details>
<summary>Hint 3: only where something was counted</summary>

Compute the logarithm only for entries above 0. They have a row and a column that are above 0 too, so nothing is divided by 0.

</details>

## Theory

### More often than by chance

If word $i$ and word $j$ had nothing to do with each other, they would meet about $\frac{R_i K_j}{S}$ times. The fraction in the logarithm compares the real count with that. A value of 0 means "as often as by chance", $\ln 2$ means twice as often.

Pairs that meet less often than by chance would get a negative number, and those that never meet $-\infty$. In a small text, most pairs never meet by accident, so these values are mostly noise. They are set to 0.

### What it has to do with word2vec

For a long time, counting and learning looked like two different roads. In 2014, Levy and Goldberg showed that they meet: with $k$ random words for each real neighbor, the dot products of word2vec's vectors approach exactly this table, without the $\max$, minus $\ln k$. So the network is a way to squeeze a table with a billion entries into two narrow ones, without ever writing it down.

## Explanation

The table is symmetric, because "near" goes both ways. So each distance is counted twice, once in each direction.

The rows are as long as the vocabulary and mostly 0. To get short vectors as word2vec gives them, one takes the first few hundred [singular vectors](problem-10-low-rank-reconstruction) of the table. For small collections of text, this works as well as training and has no settings to try out.

Rare words are the weak spot: a word that occurs once, next to another rare one, gets a huge value from a single accident. Usually one drops words that occur fewer than five times.

## Afterwards

<details>
<summary>Why are raw counts of neighbors bad vectors for words?</summary>

Common words stand near everything and fill every row. One has to compare with how often two words would meet by chance.

</details>

<details>
<summary>What do word2vec's vectors have to do with a table of counts?</summary>

Their dot products approach the pointwise mutual information of the two words, minus a constant. The network is a compressed form of the table.

</details>
