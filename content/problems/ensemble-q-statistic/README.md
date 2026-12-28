---
name: ensemble-q-statistic
title: Three mediocre models, right in 90 % or in 40 % (diversity)
tags: [ensembles, statistics, voting]
difficulty: Intermediate
---

## Statement

Three models are each right in 6 of 10 cases, and they vote. Is the vote better than 60 %? That depends on *where* they are wrong, and the range is wider than most people think: from 40 % to 90 %. To see beforehand which kind of team one has, one measures how much each two members differ.

For two models, count the cases: $n_{11}$ in which both are right, $n_{00}$ in which both are wrong, $n_{10}$ and $n_{01}$ in which only the first or only the second one is. Two numbers are common:

$$\text{disagreement} = \frac{n_{10} + n_{01}}{N}, \qquad Q = \frac{n_{11} n_{00} - n_{10} n_{01}}{n_{11} n_{00} + n_{10} n_{01}}$$

$Q$ is 0 if the two make their mistakes independently, near 1 if they stumble over the same cases, and negative if one tends to be right where the other is wrong.

`correct` is a boolean table $(M, N)$: was model $m$ right in case $n$?

- `disagreement(correct)` returns the first number for all pairs of models, $(M, M)$.
- `q_statistic(correct)` returns the second one for all pairs, $(M, M)$.
- `majority_right(correct)` returns the share of the cases in which more than half of the models are right, as a `float`.

### Example

Three teams of three. Each single row has six ones. Only their places differ.

```python
teams = {
    "copies": ["1111110000", "1111110000", "1111110000"],
    "lucky": ["1111110000", "1110001110", "0001111110"],
    "unlucky": ["1111110000", "1111001100", "1111000011"],
}
for name, rows in teams.items():
    correct = np.array([[c == "1" for c in row] for row in rows])
    q, d = q_statistic(correct), disagreement(correct)
    print(name, majority_right(correct), "Q", q[0, 1].round(2), "differ", d[0, 1])
```

```text output
copies 0.6 Q 1.0 differ 0.0
lucky 0.9 Q -0.5 differ 0.6
unlucky 0.4 Q 0.33 differ 0.4
```

### Rules

- Where the denominator of $Q$ is 0, the entry is `nan`, without a warning from NumPy.
- $M$ and $N$ are at least 1. No loops.
- `correct` is not changed.

### Hints

<details>
<summary>Hint 1: count all pairs at once</summary>

With `c = correct.astype(int)`, the product `c @ c.T` has the shape $(M, M)$. What does its entry $(i, j)$ count? Which product counts the cases in which both are wrong?

</details>

<details>
<summary>Hint 2: a division that may fail</summary>

`np.divide(a, b, out=..., where=b != 0)` divides only where the condition holds, and leaves what was in `out` elsewhere. What should be there beforehand?

</details>

## Theory

### How 60 % becomes 90 %, or 40 %

Three rows with six ones each have 18 right answers together. A case is won with two of them. Whoever spends two on each case wins nine cases: 90 %. A third right answer in the same case is wasted.

The unlucky team spends three on each of four cases, which are 12. The other six are scattered over six cases, one in each, where they lose one to two. So a vote can be *worse than each of its members*. For [means of numbers](ensembles-error-ambiguity-decomposition) this cannot happen, and for votes it can.

### What Q is made of

If two models are independent, the odds that the second one is right are the same whether the first one is right or not: $n_{11} / n_{10} = n_{01} / n_{00}$. Multiplied out, $n_{11} n_{00} = n_{10} n_{01}$, and the numerator is 0. The denominator keeps the result between $-1$ and $1$.

## Explanation

In the lucky team, each pair differs in 6 of 10 cases, and $Q$ is clearly negative. But look at the unlucky team: its pairs differ too, and its $Q$ is above 0 while the vote loses. Numbers for pairs say something about the tendency, and nothing certain about the vote of three. If you can, measure the vote itself.

In practice, $Q$ lies between 0.5 and 0.99 for models that were trained on the same data. A new member with $Q = 0.98$ to all others will change nothing. One with 0.7 is worth a try, even if it is a little weaker.

Do not choose a team by its diversity alone. The easiest way to be different is to be wrong: a model that answers at random has $Q$ near 0 with everybody.

The disagreement has one advantage. It can be counted without knowing the truth if one compares the *answers*. For two classes, two models differ in being right exactly when they give different answers.

## Afterwards

<details>
<summary>Can the majority vote of three models be worse than each single one?</summary>

Yes, if they are right together on the same cases and alone on the others. Three times 60 % can give 40 %, and also 90 %.

</details>

<details>
<summary>What does Q = 0 say about two models, and what Q close to 1?</summary>

With 0, their mistakes are independent. Close to 1, they are wrong on the same cases, and the second one adds little.

</details>
