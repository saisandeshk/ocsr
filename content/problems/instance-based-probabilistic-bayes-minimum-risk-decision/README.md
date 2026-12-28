---
name: instance-based-probabilistic-bayes-minimum-risk-decision
title: Unlikely, and still the right thing to assume (minimum risk)
tags: [decisions, probability, classification]
difficulty: Beginner
---

## Statement

A model says: with 10 % probability, this mushroom is poisonous. The most likely answer is "edible", and nobody should eat it. What to *do* is another question than what is *likely*. It depends on what each mistake costs, and there may be a third way: ask an expert.

A table of costs has a row for each truth and a column for each action. The expected cost of an action is its mean cost over the possible truths, weighted by their probabilities:

$$R(a) = \sum_{k} P(k)\, C_{k,a}$$

The best action is the one with the smallest expected cost.

- `best_actions(P, costs)` returns the pair `(actions, risks)`: for each row the number of the best action, $(N,)$, and its expected cost, $(N,)$. `P` is $(N, K)$, the probabilities of the classes, and `costs` is $(K, A)$. There can be more or fewer actions than classes.
- `alarm_from(miss, false_alarm)` is for two classes and two actions: raise the alarm or not. A missed case costs `miss`, a false alarm costs `false_alarm`, and right answers cost nothing. Return the probability at which both actions cost the same, as a `float`. Above it, one should raise the alarm.

### Example

The classes are "edible" and "poisonous". The actions are to eat, to throw away, and to ask an expert, who takes 2.

```python
costs = np.array([
    [0.0, 5.0, 2.0],
    [1000.0, 0.0, 2.0],
])
P = np.array([[0.999, 0.001], [0.9, 0.1], [0.3, 0.7]])
actions, risks = best_actions(P, costs)
print([["eat", "throw away", "ask"][a] for a in actions], risks.round(2))
print(round(alarm_from(miss=1000, false_alarm=5), 4))
```

```text output
['eat', 'ask', 'throw away'] [1.  2.  1.5]
0.005
```

### Rules

- If several actions cost the same, the one with the smallest number wins.
- No loops. Both costs of `alarm_from` are above 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a sum over the truths</summary>

Which axis of `P` and which axis of `costs` stand for the classes? A matrix product adds up over exactly this pair of axes. What is the shape of the result?

</details>

<details>
<summary>Hint 2: where both are equal</summary>

With the probability $p$ for a real case, staying quiet costs $p \cdot \text{miss}$ on average. What does the alarm cost?

</details>

## Theory

### The rule "take the most likely class" is a special case

Let every mistake cost 1 and every right answer 0. Then the expected cost of answering $a$ is the sum of the probabilities of all other classes, $1 - P(a)$. It is smallest for the class with the largest probability. So whoever takes the `argmax` has decided, perhaps without noticing it, that all mistakes are equally bad.

### Where the threshold comes from

Quiet costs $p \cdot m$, and the alarm costs $(1 - p) \cdot f$. They are equal at

$$p = \frac{f}{f + m}$$

If a miss is 200 times as bad as a false alarm, one should raise the alarm from half a percent on. Only the *ratio* of the costs matters, and not their unit.

## Explanation

The third column of the table is what makes this more than a threshold. Asking always costs 2. It is the best action where both others are worse, in the region of doubt. At 0.1 % the risk of eating is 1, less than the 2 of the expert. At 70 %, throwing away costs 1.5, and one need not ask either. This is how one builds systems that hand over the difficult cases to a person and decide the clear ones alone.

All of it stands on the probabilities. If the model says 0.1 % where 3 % would be right, the table multiplies this mistake by 1000. So the probabilities have to be [honest](evaluation-calibration) before one calculates with them. If the training data were [thinned out](data-science-class-imbalance), they have to be corrected first.

Training and deciding stay apart this way. The model learns probabilities once. If the price of an expert changes, only the table changes, and nothing is trained anew. To measure afterwards what the decisions have cost, there is the [mean cost](evaluation-cost-sensitive-error).

## Afterwards

<details>
<summary>When is the most likely class also the best decision?</summary>

When all mistakes cost the same.

</details>

<details>
<summary>A miss costs m and a false alarm f. From which probability on do you raise the alarm?</summary>

From $f / (f + m)$ on.

</details>

<details>
<summary>How does "ask a person" enter the calculation?</summary>

As one more action, with a column of its own in the table of costs. It wins where every other action is too risky.

</details>
