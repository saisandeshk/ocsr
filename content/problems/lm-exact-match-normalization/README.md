---
name: lm-exact-match-normalization
title: The same answer in other words
tags: [evaluation, text]
difficulty: Beginner
---

## Statement

"Who built the tower?" The reference says `Gustave Eiffel`, and the model answers `The company of Gustave Eiffel.` Compared letter by letter, the score is 0. So a benchmark for short answers does two things. It first brings both texts into the same form, and it counts words that agree, not only whole answers.

Write three functions:

- `normalize_answer(s)`: small letters, then every punctuation mark in `string.punctuation` deleted, then the words `a`, `an` and `the` deleted, then single spaces between the words and none at the ends.
- `exact_match(prediction, golds)`: 1.0 if the prediction equals one of the references after normalizing, or else 0.0.
- `token_f1(prediction, gold)`: with the words of both after normalizing, let $c$ be the number of words that they have in common, where a word that occurs twice in both counts twice. Then precision is $c$ by the number of words in the prediction, recall $c$ by the number in the reference, and the result is their harmonic mean

$$F_1 = \frac{2 \cdot \text{precision} \cdot \text{recall}}{\text{precision} + \text{recall}}$$

### Example

```python
print(normalize_answer("  The  U.S. Army's  (first) tank "))
print(exact_match("The Eiffel Tower!", ["Notre-Dame", "Eiffel tower"]))
print(token_f1("The company of Gustave Eiffel.", "Gustave Eiffel"))
```

```text output
us armys first tank
1.0
0.6666666666666666
```

### Rules

- The four steps come in this order. A punctuation mark is deleted, not replaced by a space: `U.S.` becomes `us`.
- Articles go only as whole words. `another` stays.
- If one of the two texts has no words left, the F1 is 1.0 if the other has none either, or else 0.0. If nothing is in common, it is 0.0.
- All scores are floats.

### Hints

<details>
<summary>Hint 1: whole words</summary>

After `split()`, the text is a list of words. Then "delete the articles" is a condition on each word, and `" ".join` puts single spaces in between.

</details>

<details>
<summary>Hint 2: what two lists have in common</summary>

`Counter(a) & Counter(b)` keeps for each word the smaller of the two counts.

</details>

## Theory

### What the F1 of words rewards

Precision falls if the answer says too much, and recall if it leaves something out. The harmonic mean is close to the smaller one of the two, so an answer cannot win by listing everything. In the example, recall is 1 and precision $\frac12$, which gives $\frac23$.

### What it cannot see

The words count as a bag, without their order. "The dog bit the man" and "The man bit the dog" have an F1 of 1. "Not in 1987" and "in 1987" have 0.8. And "4" and "four" have 0. Such a score is good for comparing two systems over thousands of questions, where these accidents happen to both. For a single answer, it means little.

## Explanation

The order of the steps matters. If the articles were deleted before the punctuation, `(the)` would survive as `the`.

These are the rules of the SQuAD benchmark, and many others have taken them over. If you compare your numbers with published ones, take exactly their rules. A small change, such as a space in place of a hyphen, can move a score by more than the difference between two models.

With several references, one takes the best F1 over all of them. People say the same thing in many ways, and a model should not pay for that.

## Afterwards

<details>
<summary>Why does one normalize two answers before comparing them?</summary>

Capital letters, punctuation and articles do not change the meaning. Without normalizing, the score measures the style of the answer.

</details>

<details>
<summary>What does a low precision of words mean, and what a low recall?</summary>

Low precision: the answer contains many words that are not in the reference. Low recall: words of the reference are missing.

</details>
