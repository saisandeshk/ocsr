---
name: production-inference-pick-model-under-budget
title: The small model first, the large one if in doubt
tags: [serving, cost]
difficulty: Intermediate
---

## Statement

Most questions are of a simple kind, and a small model answers them as well as a large one, for a twentieth of the price. If one could tell which ones, one would send only the others to the large model. The small one can help: it says how sure it is. So ask it first. If its confidence is at least some limit, take its answer. Otherwise ask the large one, and pay for both.

Where should the limit be? One finds it on questions with known answers. For each of $N$ questions, there is `sure`, the confidence of the small model, and two booleans, whether the small one and the large one are right. Asking the small one costs `price[0]` per question, the large one `price[1]`.

Write

- `cascade(sure, small, large, price, limit)`: the pair `(accuracy, cost)`, both as means over the questions, if one works with this limit.
- `best_limit(sure, small, large, price, budget)`: the limit with the highest accuracy among those whose mean cost is at most `budget`. Try as limits all values that occur in `sure`, and `math.inf` ("always ask both"). Of several equally accurate ones, take the cheapest, and of those the smallest limit. If none fits into the budget, return `None`.

### Example

```python
rng = np.random.default_rng(0)
hard = rng.random(5000)
small, large = rng.random(5000) > hard, rng.random(5000) > 0.4 * hard
sure = 1 - hard + rng.normal(0, 0.1, 5000)
for limit in (-math.inf, 0.5, math.inf):
    print(limit, cascade(sure, small, large, (1, 20), limit))
limit = best_limit(sure, small, large, (1, 20), budget=8)
print(round(limit, 2), cascade(sure, small, large, (1, 20), limit))
```

```text output
-inf (0.5088, 1.0)
0.5 (0.732, 11.06)
inf (0.8092, 21.0)
0.35 (0.6802, 7.996)
```

### Rules

- "At least the limit" takes the small model's answer.
- Both results of `cascade` are floats. $N$ is at least 1.
- For 5,000 questions, `best_limit` has to answer within a second or two. A look at all questions for each limit is too slow for 100,000, but it is fine here.

### Hints

<details>
<summary>Hint 1: one mask</summary>

`sure >= limit` says for each question whose answer counts. With `np.where`, one line gives what is right, and another one what it costs.

</details>

<details>
<summary>Hint 2: three wishes in one order</summary>

The highest accuracy, then the lowest cost, then the smallest limit. Tuples are compared from left to right, so `(-accuracy, cost, limit)` puts all three into one minimum.

</details>

## Theory

### When does a cascade pay?

Let $q$ be the share of the questions that go on to the large model. The mean cost is $p_s + q \cdot p_l$. With prices of 1 and 20 and $q = 0.3$, that is 7 instead of 20. It pays only if two things are true: the small model is much cheaper, and its confidence says something. If the confidence is noise, then the cascade is a coin, and one gets a mixture of both accuracies for a mixture of both prices.

The cascade can even be *better* than the large model alone, if the small one is right on some questions where the large one is wrong, and knows it.

### Where the confidence comes from

For a classifier, one takes the largest probability. For a language model, there is the mean probability of the tokens, or one asks it five times and looks at how often it says the same. What such a number means in terms of being right has to be [measured](evaluation-calibration) and changes from task to task. The limit takes care of that, since it is chosen on real questions.

## Explanation

Trying each value of `sure` is enough: between two neighboring values, the same questions go on, so nothing changes.

For many questions, sort them by confidence once. Then a running sum gives accuracy and cost for all limits in a single pass, as for a [ROC curve](evaluation-threshold-optimization).

The limit that is best on 5,000 questions was chosen on them, so its accuracy there is a bit too good. Report the one on other questions.

What the example does not show is time. A question that goes on waits for both models. If that is too slow, one asks both at once and pays for both, or lets a tiny *router* decide from the question alone.

## Afterwards

<details>
<summary>What does a cascade of two models need in order to pay?</summary>

A small model that is much cheaper than the large one, and a confidence that really tells which of its answers are right.

</details>

<details>
<summary>A question is passed on to the large model. What does it cost?</summary>

Both prices, and the time of both models one after the other.

</details>
