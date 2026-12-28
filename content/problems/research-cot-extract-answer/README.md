---
name: research-cot-extract-answer
title: What did it answer?
tags: [reasoning, evaluation, strings]
difficulty: Intermediate
---

## Statement

A model reasons for 300 words and ends with "So she pays $1,250.50 in total." To check 1,000 such answers, or to train on them, a program has to find the number. That sounds small, and it has changed the results of benchmarks: if the program overlooks a right answer, the model gets no point for it.

- `final_number(text)` returns the number that the text gives as its answer, as a `float`, or `None`. Look in these places, in this order. The first one that is in the text decides:
  1. What stands inside of the *last* `\boxed{…}`. Mathematical texts mark their results like that.
  2. What follows after the last "answer is", in large or small letters. The first number there counts.
  3. The whole text. The *last* number counts.
- `accuracy(texts, answers)` returns the share of texts whose number equals the right answer. A text without a number is wrong.

A number may have a minus, commas between groups of three digits, and digits after a point: `-3`, `1,250`, `0.5`, `1,250.50`. A point at the end of a sentence does not belong to it, and neither does a sign such as `$` or `%`.

### Example

```python
texts = [
    "2 + 3 = 5, and 5 x 4 = 20. So she pays 20.",
    "The answer is 18. Check: 9 x 2 = 18, and 18 - 2 = 16.",
    r"We get \boxed{7}, no, wait. With the tax it is \boxed{1,250.50}.",
    "I cannot say.",
]
print([final_number(text) for text in texts])
print(accuracy(texts, [20, 18, 1250.5, 3]))
```

```text output
[20.0, 18.0, 1250.5, None]
0.75
```

### Rules

- A minus belongs to a number only if no letter, digit or closing bracket stands right before it. So `10-12` has the numbers 10 and 12, and `x = -3` has $-3$.
- `1,250` is one number, and `1, 2` are two. `10,20` has the numbers 10 and 20, since 20 is no group of three.
- If the place that decides holds no number, the result is `None`. The later places are not asked.
- Braces inside of a box do not occur.
- Two numbers are equal if they differ by at most $10^{-6}$. `texts` has at least one entry.

### Hints

<details>
<summary>Hint 1: one pattern for a number</summary>

Write the pattern with two alternatives, in this order: one to three digits followed by at least one group of a comma and three digits, or any number of digits. After both, a point with digits may follow. If a point has no digit after it, it is not taken.

</details>

<details>
<summary>Hint 2: not in the middle of a word or a number</summary>

`(?<!...)` in front of a part says what must not stand before it, without taking it. `(?!\d)` after a group says that no further digit may follow, so that `1,2505` is not read as 1,250.

</details>

<details>
<summary>Hint 3: the last one of something</summary>

`re.findall` returns all of them in order. For "answer is", `text.lower().rpartition(...)` splits at the last place.

</details>

## Theory

### Why three places

Models have been trained on texts of different kinds. Some always end with a box, others with a sentence, others with neither. If a program only knows the box, it measures whether the model knows the *form*. That is why the same model gets 60 points in one report and 75 in another.

The order matters. The last number of a text is a weak guess: after the answer often comes a check, a unit or the number of a source. So the clear signs come first.

### A rule against luck

If a box is empty or holds only words, the function does not go on searching. The model has said clearly what its answer is, and it is no number. A program that goes on until it finds the right number somewhere would give points for luck.

## Explanation

The commas are the trap. `float("1,250")` is an error, and `split()` leaves the point of the sentence at the number. The pattern takes care of both, and only then the commas are deleted.

For [training with rewards](lm-group-relative-advantages), the function is part of the reward. A model finds out what it accepts. If "the last number counts", it will learn to write several numbers, of which the last one is a guess. So one asks for one fixed form, and gives nothing for anything else.

Real graders go further: `1/2` and `0.5` are equal, and so are `50 %` and `0.5` in some tasks. For formulas, a program for algebra has to decide. What is compared as [words](lm-exact-match-normalization) needs yet another form.

## Afterwards

<details>
<summary>Why can two reports give very different scores for the same model on the same questions?</summary>

They may look for the answer in different places. If a right answer is not found, it counts as wrong. So the program that reads the answers has to be the same for all models.

</details>

<details>
<summary>What can go wrong if the last number of the text always counts as the answer?</summary>

After the answer often comes a check, a unit or a source with other numbers. Clear signs, such as a box or "the answer is", should decide first.

</details>
