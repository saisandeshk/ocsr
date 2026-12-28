---
name: rl-alignment-grpo-group-relative-advantage
title: What everybody gets right teaches nothing
tags: [reinforcement-learning, data, probability]
difficulty: Intermediate
---

## Statement

In [GRPO](lm-group-relative-advantages), a model answers each question $G$ times, and every answer is compared with the others in its group. If all of them are right, or all wrong, there is nothing to compare: every advantage is 0, and the whole group was written for nothing. Writing answers is the most expensive part of the training. So it pays to ask questions that the model sometimes gets right.

- `chance_to_learn(p, G)` returns the probability that a group of $G$ answers has at least one right and at least one wrong one, if each is right with the probability $p$. `p` is an array of any shape, and so is the result.
- `choose_questions(right, tried, G, count)` picks the questions for the next round. For $Q$ questions, `right` and `tried` say how often each was answered correctly so far, and how often it was tried, both $(Q,)$. Estimate the probability of a right answer as

$$\hat p = \frac{\text{right} + 1}{\text{tried} + 2}$$

  and return the numbers of the `count` questions with the highest chance to learn, the best one first. If two have the same chance, the one with the smaller number comes first.

### Example

Groups of 8, for questions of which a model gets 1 %, 10 %, half, or 99 % right. Then the choice of three from five questions, of which the third was never tried.

```python
print(chance_to_learn(np.array([0.01, 0.1, 0.5, 0.99]), 8).round(2))
right, tried = np.array([0, 16, 0, 2, 15]), np.array([16, 16, 0, 16, 16])
print(choose_questions(right, tried, 8, 3))
```

```text output
[0.08 0.57 0.99 0.08]
[2 3 4]
```

### Rules

- $G$ is at least 1. With a single answer, there is never anything to compare.
- `right` is never larger than `tried`. Both hold whole numbers.
- Two chances that differ by at most $10^{-12}$ count as equal.
- `count` is at most $Q$. The result is an array of whole numbers, $(\text{count},)$.

### Hints

<details>
<summary>Hint 1: the two cases in which nothing is learned</summary>

All $G$ are right, or all $G$ are wrong. How likely is each of them? The two cannot happen together, except for one value of $G$.

</details>

<details>
<summary>Hint 2: sorting with ties</summary>

`np.argsort` with `kind="stable"` keeps the order of equal entries. It sorts upwards. What does that mean for the sign? And equal chances may differ in the last digit, so round before you sort.

</details>

## Theory

### How wide the useful range is

A group teaches something with the probability $1 - p^G - (1 - p)^G$. For $p = \frac12$ and 8 answers, that is 99 %. It stays above one half as long as $p$ lies between 8 % and 92 %. Outside of this range it falls quickly: for a question that the model gets right once in a hundred times, 92 of 100 groups are for nothing.

Larger groups make the range wider. With 64 answers, a question with $p = 1 \%$ still gives something to learn in 47 % of the cases. But each group costs eight times as much. For the same number of answers, eight groups of 8 catch *something* equally often. What a large group brings is a better comparison.

### Why add one and two

After 0 right answers of 16, the share is 0, and the chance to learn would be exactly 0. The question would never be asked again, even when the model has become much better. With $\frac{1}{18}$, it stays possible. And a question that was never tried gets $\frac12$: it is asked first, because nothing is known about it.

This is *Laplace's rule*. It is the mean of all probabilities that are possible after what was seen, if before that all were equally plausible.

## Explanation

The model changes during the training, so old counts say little about it. In practice, one counts only the last few rounds, or lets old counts fade.

There is a risk in choosing like this. Questions that everybody gets right are never asked again, and the model can forget them without anybody noticing. So one keeps a small share of all questions in every round.

The other way to use the same thought is to choose the questions before the training: a small sample of answers for each of them, and those with 0 or 100 % right are thrown out. Many published data sets for training with rewards were made in this way.

If the points are more than right and wrong, the spread within the group takes the place of this probability.

## Afterwards

<details>
<summary>Why does a group with only right answers teach nothing in GRPO?</summary>

Every answer is compared with the mean of its group. If all have the same reward, every difference is 0.

</details>

<details>
<summary>Which questions are worth asking?</summary>

Those that the model sometimes gets right. With 8 answers for each question, the chance to learn is above one half if between 8 % and 92 % of the answers are right.

</details>
