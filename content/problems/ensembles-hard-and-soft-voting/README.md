---
name: ensembles-hard-and-soft-voting
title: Two who guess against one who knows (hard and soft voting)
tags: [ensembles, voting, probability]
difficulty: Beginner
---

## Statement

Three models look at a picture. Two think it is a cat, with 55 % each. The third says dog, with 95 %. Who is right? If each model has one vote, the cat wins two to one. If the probabilities count, the dog wins. Both ways are in use, and there is a third one.

- *Hard voting* takes the class that each model likes best, and the class with the most votes wins.
- *Soft voting* takes the mean of the probabilities, and the class with the largest mean wins.
- *Multiplying* takes the product of the probabilities for each class. It treats the models as independent witnesses. One who says "impossible" can stop all others.

Write `hard_vote(P)`, `soft_vote(P)` and `product_vote(P)`. `P` has the shape $(M, N, K)$: the probability that model $m$ gives to class $k$ for row $n$. Each returns the winning class for each row, $(N,)$, as whole numbers.

### Example

Two classes and three rows. In the first, the two who guess meet the one who knows. In the second, all agree. In the third, two models are quite sure of class 0, and the third gives it a probability of exactly 0.

```python
P = np.array([
    [[0.55, 0.45], [0.1, 0.9], [0.9, 0.1]],
    [[0.55, 0.45], [0.2, 0.8], [0.9, 0.1]],
    [[0.05, 0.95], [0.3, 0.7], [0.0, 1.0]],
])
print(hard_vote(P), soft_vote(P), product_vote(P))
print(P.mean(axis=0).round(2).tolist())
```

```text output
[0 1 0] [1 1 0] [1 1 1]
[[0.38, 0.62], [0.2, 0.8], [0.6, 0.4]]
```

### Rules

- If several classes are equally good, the smallest number wins, both within a model and among the votes.
- For the product, take a probability below $10^{-12}$ as $10^{-12}$. There can be a thousand models, and then the product itself is 0 for every class. Work with logarithms.
- No loop over the rows. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which axis is which?</summary>

The models are axis 0 and must disappear. The classes are the last axis, and `argmax` goes over them. In which order do the two steps come for hard voting, and in which for soft voting?

</details>

<details>
<summary>Hint 2: counting votes without a loop over rows</summary>

`np.eye(K)[choice]` turns an array of classes into rows with a single 1. If `choice` has the shape $(M, N)$, what is the shape of the result, and over which axis do you add it up?

</details>

## Theory

### What gets lost in a hard vote

A hard vote throws away how sure a model was. That is a loss if the numbers mean something. If a model says 95 % and is right in 95 % of such cases, its sureness is information. The mean uses it.

If the numbers mean nothing, it is a protection. Suppose that one of the models always says 99.9 %, right or wrong. In the mean it overrules two honest models with 60 %. In a hard vote it has one vote, like everybody else.

### When multiplying is right

Suppose the models saw *different* evidence, and each class was equally likely before. Then [Bayes' rule](problem-19-bayes-posterior) says that the probabilities are multiplied. Models that were trained on the same data have not seen different evidence. They repeat each other, and the product counts the same reason several times.

## Explanation

The order of the steps is the whole difference: `argmax` first and then count, or mean first and then `argmax`.

In the third row the product votes for class 1, although two models are 90 % sure of class 0. The probability of 0 comes from a model that has never seen such a case, perhaps because it was trained without [smoothing](lm-laplace-smoothing). Without the floor of $10^{-12}$ no other opinion could ever make up for it. Even with the floor, it takes thirteen models with 90 %.

Forests in scikit-learn vote softly: each tree gives the shares of the classes in its leaf, and the forest takes the mean. `VotingClassifier` votes hard unless it is told otherwise. Before you vote softly with models of different kinds, look whether their [probabilities can be trusted](evaluation-calibration). A naive Bayes classifier and a boosted tree say 99 % for very different reasons.

## Afterwards

<details>
<summary>When does soft voting give another result than hard voting?</summary>

When a minority is much surer than the majority. The mean takes the sureness into account, and the count does not.

</details>

<details>
<summary>What must be true of the models before soft voting is a good idea?</summary>

Their probabilities must mean the same: 90 % is right in nine of ten cases. One that is always sure overrules all others.

</details>

<details>
<summary>What does a single probability of 0 do when probabilities are multiplied?</summary>

It rules the class out, whatever the other models say.

</details>
