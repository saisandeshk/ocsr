---
name: lm-bleu-score
title: Pieces that agree
tags: [evaluation, translation, strings]
difficulty: Intermediate
---

## Statement

For fifteen years, translations by machines were compared with a number that knows no grammar and no meaning. *BLEU* counts how many pieces of the translation also stand in one that a person has made. For thousands of sentences, this crude count agrees surprisingly well with what people say about the quality.

The pieces are n-grams, $n$ words in a row, for $n$ from 1 to 4. Two rules keep the count honest:

- **No piece counts more often than it stands in the reference.** "the the the the" would otherwise be perfect for every sentence with a "the".
- **Too short costs points.** The single word "the" would otherwise be perfect as well.

Both are computed for a whole collection of sentences, not for each one. For each $n$, let $h_n$ be the number of pieces in *all* translations that also stand in their references, and $t_n$ the number of all pieces in the translations. With $c$ and $r$ as the number of words in all translations and in all references,

$$\text{BLEU} = \min\left(1,\; e^{1 - r/c}\right) \cdot \left(\prod_{n=1}^{4} \frac{h_n}{t_n}\right)^{1/4}$$

- `matches(candidate, reference, n)` returns the two counts for a single sentence, `(hits, total)`. Both sentences are lists of words. If a piece stands twice in the candidate and once in the reference, that is one hit.
- `bleu(candidates, references, max_n=4)` returns the score for the collection, a `float` between 0 and 1. The reference for `candidates[i]` is `references[i]`.

### Example

The famous case for the first rule. Then two sentences: the second one has no four words in a row that agree and would get 0 by itself. In the collection it counts for what it is.

```python
print(matches("the the the the".split(), "the cat is on the mat".split(), 1))
good = "the cat sat on the old mat".split(), "the cat sat on the mat".split()
fair = "a dog ran over the wet road".split(), "the dog ran across the road".split()
for pairs in ([good], [fair], [good, fair]):
    candidates, references = zip(*pairs)
    print(round(bleu(candidates, references), 3))
```

```text output
(2, 4)
0.643
0.0
0.387
```

### Rules

- If $h_n$ or $t_n$ is 0 for some $n$, the score is 0.0. So it is without any word in the translations.
- A sentence with fewer than $n$ words has no pieces of the length $n$.
- `max_n` takes the place of the 4 in the formula, also in the root.

### Hints

<details>
<summary>Hint 1: counting with a limit</summary>

`Counter` counts the pieces of a sentence, as tuples. For two counters, `a & b` keeps the smaller count of each piece.

</details>

<details>
<summary>Hint 2: add first, divide later</summary>

Go through the lengths $n$. For each one, add up the hits and the totals of all sentences, and only then divide.

</details>

<details>
<summary>Hint 3: the root of a product</summary>

The fourth root of a product of four numbers is their geometric mean: $e$ to the power of the mean of their logarithms. What about a 0 among them?

</details>

## Theory

### What the lengths are good for

Single words show whether the right things are mentioned. Longer pieces show whether they stand in a natural order: a list of the right words in a wrong order has many hits for $n = 1$ and hardly any for $n = 4$. The geometric mean is low as soon as one of the four is low.

### Why precision alone

The count divides by the pieces of the *translation*. What it has left out does not show there. The factor in front takes care of that in a rough way: a text with half as many words as the reference is multiplied by $e^{1 - 2} = 0.37$.

### For a whole collection

Most single sentences have no four words in a row in common with the reference, and their score would be 0. So the mean of the scores of the sentences would say little. Adding up the counts first gives every *word* the same weight, and the zeros disappear among thousands of sentences.

## Explanation

The score depends on how the text was split into words, and whether capital letters count. Two reports may differ by several points for the same translations because of that. The tool `sacrebleu` fixes all such choices and prints them along with the score.

With several references for a sentence, a piece counts as often as it stands in the one that has it most often. In the length factor, the reference counts whose length is closest.

BLEU sees no meaning. "The hotel is not far from the station" and "The hotel is far from the station" agree nearly completely. A good translation in other words gets a low score. For systems of today, which all write fluently, models that were trained on the votes of people judge better. As a cheap check that nothing broke, BLEU is still used every day.

## Afterwards

<details>
<summary>Why does BLEU limit how often a piece may count?</summary>

Otherwise one could repeat a common word. A piece counts at most as often as it stands in the reference.

</details>

<details>
<summary>Why is BLEU computed for the whole collection and not as a mean over the sentences?</summary>

Many single sentences have no four words in a row in common with the reference and would get 0. Added up over all sentences, the counts are never so thin.

</details>
