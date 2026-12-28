---
name: lm-rouge-scores
title: What has the summary kept?
tags: [evaluation, dynamic-programming, strings]
difficulty: Intermediate
---

## Statement

A person has written a summary of a page, a model another one. Did the model keep what matters? Pieces of words in a row, as in [BLEU](lm-bleu-score), are too strict for that: whoever inserts a word breaks every piece around it. *ROUGE-L* looks for the longest list of words that stands in both texts in the same order, with any gaps between them.

```text
reference   the  bank  raised  its  rate  in  May
summary     in  May  the  bank  has  raised  the  rate
in common   the  bank  raised  rate
```

"in May" stands in both as well, but at the other end. The four words of the last line are the longest list.

- `in_common(candidate, reference)` returns such a list for two lists of words, with the words in their order. If there are several of the same length, any of them is fine.
- `rouge_l(candidate, reference)` returns three floats. With $\ell$ as the length of this list, *precision* is $\ell$ divided by the number of words in the candidate, and *recall* is $\ell$ divided by the number in the reference. The third one is their harmonic mean $\frac{2PR}{P + R}$.

### Example

The two sentences from above. Then a summary that copies the reference and goes on talking: its recall is perfect, and its precision shows the price.

```python
reference = "the bank raised its rate in May".split()
summary = "in May the bank has raised the rate".split()
print(in_common(summary, reference))
print([round(x, 2) for x in rouge_l(summary, reference)])
print([round(x, 2) for x in rouge_l(reference + summary * 3, reference)])
```

```text output
['the', 'bank', 'raised', 'rate']
[0.5, 0.57, 0.53]
[0.23, 1.0, 0.37]
```

### Rules

- If one of the texts has no words, or nothing is in common, all three numbers are 0.0.
- The texts have up to 1,000 words. Trying all lists is not possible: there are $2^{1000}$ of them.
- Neither list is changed.

### Hints

<details>
<summary>Hint 1: a table for the beginnings</summary>

Let $L[i, j]$ be the length of the longest common list of the first $i$ words of one text and the first $j$ words of the other. What is it if the words $i$ and $j$ are the same? And if they are not, one of the two is not needed.

</details>

<details>
<summary>Hint 2: from the lengths to the words</summary>

Begin at the lower right corner of the table. If the two words there are the same, this word belongs to the list, and you go up and to the left. Otherwise go to the neighbor that has the same number as you.

</details>

## Theory

### The table

If the last words agree, one can always use them, and the rest is a smaller problem of the same kind:

$$L[i, j] = \begin{cases} L[i-1, j-1] + 1 & \text{if both words are the same} \\ \max(L[i-1, j],\; L[i, j-1]) & \text{otherwise} \end{cases}$$

The row and the column for no words at all are 0. For two texts of 1,000 words, that is a million small steps. It is the same [longest common subsequence](sheet-longest-common-subsequence) with which `diff` shows what has changed in a file.

### Why the order counts

Two texts with the same words in another order can say very different things. A list that has to keep the order gives points only for what is said in the same sequence. In the example, "in May" does not count although both texts have it. That is the price for a rule that is so short.

## Explanation

Recall was the first idea of ROUGE, and the R stands for it: how much of what a person found important is there? But a text that copies everything has a perfect recall. So most reports give the harmonic mean, or cut all summaries to the same length.

The list itself is more useful than its length. If a score surprises you, look at the words in common: often it is nothing but "the", "of" and "in".

Like every count of words, it knows no other way of saying things. "The rate went up" gets next to nothing here. That is why the numbers are good for comparing similar systems, and no measure of how good a summary is. Whether it is *true* is not even asked.

## Afterwards

<details>
<summary>What does ROUGE-L count?</summary>

The longest list of words that stands in both texts in the same order, with gaps allowed. Divided by the length of the reference, that is the recall.

</details>

<details>
<summary>How does one get the common words themselves out of the table of lengths?</summary>

From the last corner backwards. Where both words agree, take the word and go to the smaller problem for both. Otherwise go to the neighbor with the same length.

</details>
