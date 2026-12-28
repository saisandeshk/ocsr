---
name: research-sc-majority-vote
title: The right paths meet, the wrong ones scatter
tags: [reasoning, sampling, probability]
difficulty: Advanced
---

## Statement

Ask a model the same question ten times, with a temperature above 0. It reasons in ten ways and arrives at several answers. *Self-consistency* takes the answer that comes up most often. Nobody has to judge the reasoning, and it helps even if the model is right in less than half of its attempts: there are many ways to be wrong, and mostly one to be right.

Write two functions.

- `vote(answers)` returns the most frequent answer and its share of the votes. `None` stands for an attempt that came to no answer, and it is no vote. Among equally frequent answers, the one that came first wins. Without any vote, return `(None, 0.0)`.
- `chance_right(right, wrong, n)` returns the probability that the vote of $n$ independent attempts is right. An attempt gives the right answer with the probability `right`, and the wrong answers with the probabilities in the list `wrong`. The vote counts as right if the right answer comes up *more often than each* of the wrong ones. A tie counts as lost.

### Example

Two models are right in 40 % of their attempts. The first has one favorite mistake, the second has six different ones.

```python
print(vote([18, 26, None, 18, 17]))
for n in (1, 5, 15, 45):
    one = chance_right(0.4, [0.6], n)
    six = chance_right(0.4, [0.1] * 6, n)
    print(f"{n:2} attempts:  {one:.2f}  {six:.2f}")
```

```text output
(18, 0.5)
 1 attempts:  0.40  0.40
 5 attempts:  0.32  0.51
15 attempts:  0.21  0.82
45 attempts:  0.09  0.99
```

### Rules

- `right` and all of `wrong` add up to 1. `wrong` can be empty.
- $n$ is at least 1 and at most 100.
- The probability is exact up to $10^{-9}$, so it cannot come from trying it out.

### Hints

<details>
<summary>Hint 1: fix the votes for the right answer</summary>

Say that the right answer has $r$ votes. Then every wrong one may have at most $r - 1$, and together they have $n - r$. Add up the probabilities of all these cases, for every $r$ from 1 to $n$.

</details>

<details>
<summary>Hint 2: how likely is one distribution of votes</summary>

The probability of exactly $r$ right votes and $c_1, c_2, \dots$ for the wrong answers is

$$n!\ \frac{p^r}{r!}\ \frac{q_1^{c_1}}{c_1!}\ \frac{q_2^{c_2}}{c_2!} \cdots$$

It is a product with one factor for each answer. So the wrong answers can be added one after the other.

</details>

<details>
<summary>Hint 3: a table that grows by one answer at a time</summary>

Let `ways[m]` be the sum of the products over all ways in which the wrong answers so far share $m$ votes. For the next answer with the probability $q$, a new `ways[m]` is the sum of `ways[m - c]` $\cdot\, q^c / c!$ over all allowed $c$. That is what `np.convolve` computes.

</details>

## Theory

### When does voting help?

With more and more attempts, the share of each answer comes close to its probability. So in the end, the most *likely* answer wins. If it is the right one, the chance goes to 1, even if it is far below one half. If some mistake is more likely, the chance goes to 0. The vote makes a model more certain of what it believes anyway, and that includes its favorite mistakes.

In the example, 0.4 against 0.6 gets worse with every attempt, and 0.4 against six times 0.1 gets better.

### Why the answers have to differ

The formula needs independent attempts. At a temperature of 0, all attempts are the same, and their vote is worth one. Whatever makes the paths differ, a temperature of 0.7 or another wording of the question, is what makes voting work.

## Explanation

The sum over all distributions of votes would have too many terms: 45 votes for six answers can be shared in more than two million ways. The table joins all of them that have the same number of votes in total, since the rest does not depend on how they came about.

Dividing by factorials keeps all numbers small. Without that, one would multiply binomial coefficients such as $\binom{100}{50} \approx 10^{29}$ with tiny powers, which works as well as long as it stays below the largest float.

Before the vote, the answers have to be [written in the same way](lm-exact-match-normalization): `18`, `18.0` and `$18` are one answer. If they are counted as three, they take the votes from each other, as wrong answers do.

The share is useful by itself. If 9 of 10 paths agree, the answer is right more often than if 3 of 10 do. A program can ask more often, or ask a person, where the share is low.

## Afterwards

<details>
<summary>A model is right in 40 % of its attempts. When does a vote of many attempts help it?</summary>

When every single wrong answer is less likely than 40 %. In the long run, the most likely answer wins the vote, and it does not need more than half.

</details>

<details>
<summary>Why does self-consistency need a temperature above 0?</summary>

Without chance, all attempts are the same, and a vote of equal answers says nothing new.

</details>
