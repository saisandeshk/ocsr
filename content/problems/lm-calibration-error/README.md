---
name: lm-calibration-error
title: Right, and too sure of it
tags: [evaluation, calibration, classification]
difficulty: Intermediate
---

## Statement

A model is right in 82 % of its answers and says "95 % sure" on average. The answers are fine. The numbers beside them are not, and whoever relies on them is misled. Large networks tend to be like that, because their training goes on rewarding certainty after the answers are right.

There is a repair with a single number. Divide all scores by a *temperature* $T$ before the softmax:

$$p = \text{softmax}(z / T)$$

A $T$ above 1 makes every answer less certain, and none of the answers changes. Which $T$ is right is learned from examples that were not used for the training.

Scores are $(N, C)$, one row for each example, and `labels` $(N,)$ holds the correct classes.

- `nll(scores, labels, T)` returns the mean of $-\ln p_y$ for the correct classes $y$, a `float`.
- `best_temperature(scores, labels)` returns the $T$ between 0.05 and 20 with the lowest `nll`.
- `certainty(scores, T)` returns the largest probability of each row, $(N,)$: how sure the model says that it is.

`expected_calibration_error(right, certainty)` is there for you. It compares how sure the model was with how often it was [right](evaluation-calibration).

### Example

The scores of this model are three times too large. The temperature is found from 2,000 examples, and used for 2,000 others.

```python
rng = np.random.default_rng(0)
fair = 1.5 * rng.normal(size=(4000, 5))
chances = np.exp(fair) / np.exp(fair).sum(axis=1, keepdims=True)
labels = np.array([rng.choice(5, p=p) for p in chances])
scores = 3 * fair

T = best_temperature(scores[:2000], labels[:2000])
right = (scores.argmax(axis=1) == labels)[2000:]
print(f"T = {T:.2f}, right: {right.mean():.2f}")
for t in (1.0, T):
    sure = certainty(scores[2000:], t)
    error = expected_calibration_error(right, sure)
    print(f"T {t:.2f}: says {sure.mean():.2f}, error {error:.3f}")
```

```text output
T = 2.92, right: 0.58
T 1.00: says 0.82, error 0.247
T 2.92: says 0.57, error 0.016
```

### Rules

- $T$ may be off by 0.5 %.
- Scores can be 1,000 apart without an overflow.
- If the lowest value lies at an end of the range, return this end.
- `scores` is not changed.

### Hints

<details>
<summary>Hint 1: a valley with one bottom</summary>

Seen as a function of $1/T$, the loss has a single valley: it falls, and then it rises. How does one find the bottom of a valley if one can only ask for the height at a point?

</details>

<details>
<summary>Hint 2: or a slope</summary>

With $\beta = 1/T$, the derivative of $-\ln p_y$ is the expected score $\sum_j p_j z_j$ minus the score $z_y$ of the right class. It only rises with $\beta$. So look for its zero by halving the range.

</details>

## Theory

### Why one number is enough

If a network has learned the right order of the classes and has only blown up its scores, dividing brings them back. Surprisingly often this is most of what is wrong: in measurements on image classifiers, one temperature worked as well as methods with hundreds of parameters. A single number can also not adapt to chance in the data, so a few hundred examples are enough to find it.

### Why the loss and not the calibration error

The calibration error jumps when an example moves from one bin to the next, and it depends on the number of bins. The loss is smooth, and it is lowest where the probabilities are honest. So one searches with the loss, and reports the error.

The loss has a single valley in $\beta = 1/T$, since its second derivative is the variance of the scores under the model, which is never negative.

## Explanation

At the best temperature, one more thing holds: the scores that the model expects on average, $\sum_j p_j z_j$, are those of the right classes, on average. That is what a derivative of 0 says.

Searching with the examples of the training would give a $T$ near 1 or below it. There, the model is right nearly always, and its certainty looks justified.

The answers stay the same, since dividing by a positive number keeps the order. So accuracy says nothing about this repair, and no measure that looks only at the order does. What changes is what one can do with the numbers: set a [threshold](evaluation-cost-sensitive-error), ask a person when the model is unsure, or join two models.

A language model has this problem in its own way. Before it is trained with rewards, the probabilities of its tokens fit quite well. Afterwards, it is much too sure of the answers that it was praised for.

## Afterwards

<details>
<summary>What does temperature scaling change, and what does it leave alone?</summary>

It changes how certain the model says it is. The answers stay the same, because the order of the classes does.

</details>

<details>
<summary>Why must the temperature not be fitted on the training data?</summary>

There, the model is right nearly always, so its certainty looks justified. Only on new examples does one see that it is too sure.

</details>
