---
name: problem-88-blended-prediction
title: "Build a team: who helps most?"
tags: [ensembles, validation]
difficulty: Beginner
---

## Statement

You have the predictions of 30 models for the same rows. The mean of all is mediocre, because the bad ones drag it down. The mean of the best three is better, but if these three make the same mistakes, a weaker model that errs elsewhere would have helped more.

So build the team one by one. Start with nobody. In each round, try every model as the next member, and take the one with which the mean of the team has the smallest error. A model can be chosen several times, and then it counts several times in the mean.

Write `pick_team(predictions, y, rounds)`. `predictions` is `(M, N)`, one row for each model, and `y`, `(N,)`, holds the right values. The error is the mean squared error. The result is the share of each model in the final team, `(M,)`: how often it was chosen, divided by `rounds`.

### Example

Models 0 and 1 are the best ones, and they make the same mistakes. Model 2 is worse than both, but it is too low where they are too high. The team takes it, and passes over model 1.

```python
y = np.zeros(4)
predictions = np.array([
    [1.0, 1.0, -1.0, 1.0],
    [1.1, 1.1, -1.1, 1.1],
    [-2.0, -1.0, 2.0, -1.0],
])
print((predictions**2).mean(axis=1).round(2))
shares = pick_team(predictions, y, rounds=5)
print(shares, ((shares @ predictions) ** 2).mean().round(3))
```

```text output
[1.   1.21 2.5 ]
[0.6 0.  0.4] 0.04
```

### Rules

- If several models lead to the same error, take the one with the lowest number.
- There are `rounds` rounds, also if the last ones no longer help. `rounds` is at least 1.
- No loop over the models. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: what a team is</summary>

You do not need a list of members. Which two things do you have to know about the team, to compute its mean with one more member?

</details>

<details>
<summary>Hint 2: all candidates at once</summary>

The sum of the team is `(N,)`, and the predictions are `(M, N)`. What do you get if you add them?

</details>

## Explanation

The running sum of the team is enough: with a new member, the mean is the sum plus its predictions, divided by the number of rounds so far. All $M$ candidates are tried in a single line.

The method looks only at the team, never at how good a model is alone. That is how it finds the model that errs elsewhere. If two models have errors of the same size that have nothing to do with each other, the squared error of their mean is half as large as that of each. If they make the same mistakes, the mean brings nothing.

Being able to choose a model twice gives weights: 3 of 5 rounds are a weight of 0.6. The weights are never negative and always add up to 1, so the result lies between the predictions, and it cannot run away as in [stacking with least squares](problem-87-stacked-predictions).

The predictions have to be for rows that the models were not trained on. Otherwise the one that memorized its rows is chosen in every round. And with hundreds of models and few rows, some model fits by luck. Then one stops early, or repeats the search with random halves of the models and takes the mean of the shares.

This is a well-known way to combine models that already exist, because it works for any score, not only for the squared error: only the line that computes the error changes.

## Afterwards

<details>
<summary>Why can a weaker model improve a team of better ones?</summary>

If it errs elsewhere, the errors cancel in the mean. Better models that make the same mistakes bring nothing new.

</details>

<details>
<summary>How does one get weights by adding models one at a time?</summary>

A model can be chosen several times. Its weight is how often it was chosen, divided by the number of rounds.

</details>
