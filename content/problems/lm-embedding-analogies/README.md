---
name: lm-embedding-analogies
title: "Man is to woman as king is to what?"
tags: [embeddings, word2vec]
difficulty: Beginner
---

## Statement

In a good table of word vectors, the step from *man* to *woman* is about the same as the step from *king* to *queen*. A relation between words has become a direction. So you can answer questions of the form "a is to b as c is to what?" with arithmetic: take the step from a to b, start at c, and see which word is nearest.

Write `solve_analogy(E, vocab, a, b, c)`. `E` has the shape `(V, d)`, one row for each word of the list `vocab`. The point to look at is

$$t = e_b - e_a + e_c$$

and the answer is the word whose vector has the largest cosine with it, `a`, `b` and `c` excluded:

$$\cos(e_w, t) = \frac{e_w \cdot t}{\lVert e_w \rVert \, \lVert t \rVert}$$

### Example

Six words with two numbers each. The target of the first question is `[8, 3]`. The nearest words by angle are *man* and *king*, which are excluded, and then *queen*.

```python
vocab = ["man", "woman", "king", "queen", "prince", "apple"]
E = np.array([[3, 1], [3, 2], [8, 2], [7, 4], [6, 1], [1, -6.0]])
print(solve_analogy(E, vocab, "man", "woman", "king"))
print(solve_analogy(E, vocab, "man", "woman", "prince"))
```

```text output
queen
king
```

### Rules

- The three words of the question are never the answer. All three are in `vocab`, and every word is there once.
- A word whose vector is all zeros has the cosine 0 with everything. No warning, no `nan`.
- If two words are equally near, the one that comes first in `vocab` wins.
- `E` and `vocab` stay as they were.

### Hints

<details>
<summary>Hint 1: which part of the cosine matters</summary>

You look for the largest cosine, not for its value. All words are compared with the same $t$. Does its length change which word wins? Does the length of $e_w$?

</details>

<details>
<summary>Hint 2: all words at once</summary>

`E @ t` gives the dot product of every row with $t$, shape `(V,)`. The length of every row has the same shape.

</details>

<details>
<summary>Hint 3: out of the running</summary>

If you take three rows out of `E`, the positions of the others move and no longer fit `vocab`. Which score could you give to the three words instead, so that they never win?

</details>

## Explanation

The target is the same for all words, so its length divides every score by the same number and changes nothing about the order. The length of each word's vector does matter. Without it, words with long vectors win, whatever they mean.

The three words get the score $-\infty$, and the positions stay as they are. Excluding them is not a detail. The step from *man* to *woman* is often short compared with the distances between words, so the target lies close to *king*, and *king* itself would be the answer to most questions. The well-known example of king and queen works only because of this rule.

`np.divide(…, where=lengths > 0)` divides only where there is something to divide by, and leaves the 0 from `out` at the other places.

Libraries differ in one point. Gensim's `most_similar` scales every vector to length 1 before it adds and subtracts, so each word has the same say in the target. With vectors of very different lengths that can give another answer.

## Afterwards

<details>
<summary>How do word vectors answer "a is to b as c is to what?"</summary>

With the word whose vector has the largest cosine with $e_b - e_a + e_c$, the three words of the question excluded.

</details>

<details>
<summary>Why are the three words of the question excluded?</summary>

The step from a to b is short, so the target stays close to c. Without the rule, c itself would mostly win.

</details>

<details>
<summary>"Man is to woman as king is to what?" and "man is to king as woman is to what?" Why do both have the same answer?</summary>

$e_b - e_a + e_c$ stays the same if you exchange b and c, and the excluded words are the same too.

</details>
