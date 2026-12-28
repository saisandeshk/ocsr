---
name: ensembles-weighted-majority-vote
title: How much should the expert's vote count? (weighted majority)
tags: [ensembles, voting, probability]
difficulty: Intermediate
---

## Statement

Five people judge the same case. One is right in 90 % of all cases, the others in 60 to 70 %. If each has one vote, the group is worse than the expert alone. If only the expert counts, four opinions are wasted. The right weight lies between, and there is a formula for it. For somebody who is right with the probability $p$, it is

$$w = \ln \frac{p}{1 - p}$$

provided that they make their mistakes independently of each other.

- `vote_weights(accuracy)` returns $w$ for each $p$ in the array, $(M,)$, each strictly between 0 and 1.
- `weighted_vote(answers, weights)` returns the class with the largest total weight for each row, $(N,)$. `answers` is $(M, N)$, the class that voter $m$ gives to row $n$, a whole number from 0.
- `chance_right(accuracy, weights)` returns the exact probability that the weighted vote is right when there are two possible answers and all voters judge independently. Go through all $2^M$ patterns of who is right and who is wrong. Each has a probability, the product of $p$ or $1 - p$ of each voter. The vote is right if the weights of those who are right add up to more than those of the others. If both sides are equal, count half of the probability, as for a coin.

### Example

Two groups. The columns are the best one alone, equal votes, and the weights of the formula. In the first group, the expert is so much better that the formula leaves all to them. In the second, the group beats its best member.

```python
for p in ([0.9, 0.7, 0.6, 0.6, 0.6], [0.9, 0.8, 0.8, 0.7, 0.7]):
    p = np.array(p)
    w = vote_weights(p)
    ways = np.eye(5)[0], np.ones(5), w
    print(w.round(2), [round(chance_right(p, way), 3) for way in ways])
```

```text output
[2.2  0.85 0.41 0.41 0.41] [0.9, 0.816, 0.9]
[2.2  1.39 1.39 0.85 0.85] [0.9, 0.93, 0.94]
```

### Rules

- If several classes have the same total weight, the smallest number wins in `weighted_vote`.
- A voter with $p < 0.5$ gets a negative weight: whoever is wrong most of the time is useful, if you believe the opposite.
- In `chance_right`, two sums count as equal if they differ by at most `1e-9`. `M` is at most 12. The result is a `float`.

### Hints

<details>
<summary>Hint 1: all patterns</summary>

`itertools.product((True, False), repeat=M)` gives each pattern once. With `right` as such a pattern in an array, `np.where(right, p, 1 - p).prod()` is its probability.

</details>

<details>
<summary>Hint 2: one sum instead of two</summary>

Let those who are right count $+w$ and the others $-w$. The vote is right if the sum is above 0.

</details>

## Theory

### Where the logarithm comes from

Two answers, A and B, equally likely before anybody speaks. Voter $m$ says A. If A is true, this happens with the probability $p_m$, and if B is true, with $1 - p_m$. The answers of all voters are independent, so the chances are multiplied. [Bayes' rule](problem-19-bayes-posterior) gives the odds for A against B:

$$\prod_{m \text{ says A}} \frac{p_m}{1 - p_m} \cdot \prod_{m \text{ says B}} \frac{1 - p_m}{p_m}$$

The logarithm turns this into a sum: $+\ln\frac{p}{1-p}$ for each vote for A, and the same with a minus for each vote for B. If the sum is above 0, A is more likely. So this weighted vote always takes the more probable answer, and no other rule can be right more often.

### A few numbers

| $p$ | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 0.99 |
| --- | --- | --- | --- | --- | --- | --- |
| $w$ | 0 | 0.41 | 0.85 | 1.39 | 2.20 | 4.60 |

Somebody with 90 % counts as much as five with 60 %, and more. Somebody who tosses a coin counts nothing.

## Explanation

Weights in proportion to the accuracy, 0.9 against 0.6, look sensible and hardly change anything: three weak voters still overrule the expert. The scale of accuracies is misleading. From 0.5 to 0.6 is a small step, from 0.9 to 0.99 a large one, since only a tenth of the mistakes is left.

[AdaBoost](ensembles-adaboost) uses half of this weight for its trees, which gives the same decision. There the weights are not computed after the fact: each tree is trained on what the others got wrong, so that the mistakes are as independent as possible.

The independence is the weak point. In a group of models that were trained on the same data, the mistakes agree, and the exact numbers of `chance_right` are too good. Then the weights have to be [learned from rows that are new to the models](problem-87-stacked-predictions).

## Afterwards

<details>
<summary>Which weight belongs to a voter who is right with the probability p?</summary>

$\ln \frac{p}{1-p}$, if the voters make their mistakes independently.

</details>

<details>
<summary>What is the vote of somebody worth who is wrong in 80 % of all cases?</summary>

As much as that of somebody who is right in 80 %, with the opposite sign.

</details>

<details>
<summary>Can five voters with equal votes be worse than the best of them alone?</summary>

Yes. With 90 %, 70 % and three times 60 %, the majority is right in 82 % of the cases.

</details>
