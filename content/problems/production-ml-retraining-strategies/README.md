---
name: production-ml-retraining-strategies
title: A replay that cannot see the future
tags: [evaluation, time-series]
difficulty: Intermediate
---

## Statement

Train every week or every month? On the last 7 days or on the last 60? Nobody has to guess: play last year again, day by day, with each rule, and compare the errors. Such a replay is worth something only if each model knows no more than one could have known on that day. The common mistake is the *delay*: whether a customer really canceled is known a week later. A replay that trains on yesterday's labels is too good to be true.

Write `replay(X, y, fit, every, window, delay)`. `X[t]` and `y[t]` hold the rows and the labels of day $t$: `X` has the shape $(T, M, D)$ and `y` $(T, M)$, for $T$ days with $M$ rows each. Go through the days in order. On day $t$:

1. The labels of a day $s$ are known if $s \le t - \text{delay}$. So `delay=1` means that yesterday's labels are here.
2. If at least `window` days are known, and there is no model yet or the last training was at least `every` days ago, train a new one in the morning: `fit` on the rows of the *newest* `window` days that are known, put together to $(\text{window} \cdot M, D)$ and $(\text{window} \cdot M,)$.
3. Predict day $t$ with the newest model, and note the mean squared error.

`fit(X, y)` returns a function `predict(X)`. Return the errors of the $T$ days as an array, with `nan` for days without a model.

### Example

The slope of the truth rises a little each day. Labels that come later make every rule worse.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(120, 50, 1))
y = X[:, :, 0] * np.linspace(1, 4, 120)[:, None] + rng.normal(0, 0.1, (120, 50))
for every, window, delay in ((1, 7, 1), (30, 7, 1), (30, 60, 1), (1, 7, 14)):
    errors = replay(X, y, line, every, window, delay)
    print(every, window, delay, np.nanmean(errors).round(3))
```

```text output
1 7 1 0.02
30 7 1 0.264
30 60 1 1.347
1 7 14 0.194
```

### Rules

- `fit` is called only on the days on which a new model is due, once each, with the days in their order.
- `line` in the starter is a `fit`: least squares without a constant.
- `X` and `y` are not changed.

### Hints

<details>
<summary>Hint 1: how many days are known?</summary>

On day $t$, the days $0$ to $t - \text{delay}$ are known. How many is that? With Python's way of cutting, `X[a:b]`, this number is the end `b`.

</details>

<details>
<summary>Hint 2: what to remember from day to day</summary>

The newest model, and the day on which it was trained.

</details>

## Theory

### Why the delay counts so much

A model that is trained on day $t$ is as old as the *labels* that it has seen, not as old as its training. With a delay of 14 days and a training each night, the model is always between 14 and 21 days behind, in the example with the mean age of 17. No faster schedule can change that. Whoever forgets the delay in the replay expects an error of 0.02 and gets 0.19.

### Long or short?

A long window has more rows, so the model wobbles less. But its rows are older. If the world stands still, long is better, and if it moves, short is. In the example it moves steadily, and 60 days are far too long. The best length is an outcome of the replay, not of a rule.

## Explanation

The loop keeps a model and its day of birth. Everything about time stands in one line: `known = t - delay + 1`. If all indices of the training data come from this number, the future cannot get in.

To compare two rules, compare them on the same days. Here, the rule with the window of 60 starts later than the others, and its mean leaves out the first two months.

A replay judges the rule, with its trainings, its delays and its gaps. A usual cross-validation judges one model. For a system that will be trained again and again, the first is the right question.

## Afterwards

<details>
<summary>What does a replay of past days have to respect so that its result can be believed?</summary>

On each day, only data may be used that was known on that day. Above all, labels that arrive late.

</details>

<details>
<summary>The labels arrive after two weeks. What does training every night bring?</summary>

Less than one would think. The newest labels are two weeks old, so the model is always behind by at least that much.

</details>
