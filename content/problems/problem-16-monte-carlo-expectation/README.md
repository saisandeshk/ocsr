---
name: problem-16-monte-carlo-expectation
title: How many croissants should be baked?
tags: [math, probability, simulation, decisions]
difficulty: Beginner
---

## Statement

A bakery sells 100 croissants a day on average. So it bakes 100, and wonders why it never earns what the plan says. On good days it runs out, and on bad days it throws croissants away. Neither makes up for the other. The plan has put the average into the formula, but what counts is the average *of* the formula:

$$E[f(X)] \ne f(E[X])$$

The left side has no neat formula in general. But if one has many examples $x_1, \dots, x_N$ of what a day can be like, from the till or from a simulation, it is close to a mean:

$$E[f(X)] \approx \frac{1}{N} \sum_{n=1}^{N} f(x_n)$$

Write two functions. `demand` is $(N,)$: how many croissants people wanted on each of $N$ days. Each one costs `cost` to bake and brings `price` if it is sold. What is left in the evening is worth nothing.

`mean_profit(baked, demand, cost, price)` returns the mean profit per day if `baked` croissants are baked every day, as a `float`.

`best_number(options, demand, cost, price)` returns the entry of `options`, $(M,)$, with the highest mean profit, as an `int`.

### Example

Each one costs 0.50 and brings 2.00. The plan promises 150 a day, and reality gives less. It is better to bake more than the average, since a croissant too few costs more than one too many.

```python
rng = np.random.default_rng(0)
demand = rng.normal(100, 30, size=100_000).round().clip(0)
print(round(demand.mean()), round(mean_profit(100, demand, 0.5, 2.0), 1))
best = best_number(np.arange(50, 200), demand, 0.5, 2.0)
print(best, round(mean_profit(best, demand, 0.5, 2.0), 1))
```

```text output
100 126.0
120 130.9
```

### Rules

- On no day can more be sold than were baked, or than were wanted.
- If several options are equally good, take the one that comes first in `options`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one day</summary>

You baked 100. How many do you sell if 80 are wanted, and how many if 130 are? What did you pay in both cases?

</details>

<details>
<summary>Hint 2: the best option</summary>

Use the same days for all options. How do you get the position of the largest of several means?

</details>

## Theory

### Why the average misleads

The profit does not rise evenly with the demand. Up to the number baked, each customer more brings 2 euros. Beyond, they bring nothing. So a day with 30 fewer customers loses 60 euros, and a day with 30 more wins nothing back. For every function that bends down like this, the average result is lower than the result of the average. This is *Jensen's inequality*.

### How many are best

Is it worth baking one more, the croissant number $b + 1$? It costs $c$ for certain, and brings $p$ if the demand is larger than $b$. So it pays as long as

$$p \cdot P(\text{demand} > b) > c$$

The best number is where the shelf is empty on the share $c / p$ of all days. With 0.50 and 2.00, it should run out on one day in four.

## Explanation

The mean over examples works for any $f$, however complicated: with a discount in the evening, with regular customers who stay away after an empty shelf. The formula of the theory holds only for the plain case. That is the strength of the method, which is called *Monte Carlo*. [How exact its answer is](data-science-monte-carlo-estimation) is a question of its own.

Comparing all options on the *same* days is more than a convenience. If each option had days of its own, a lucky week could make a poor option look best. With the same days, the luck is the same for all, and only the differences count.

If the days are few, the best number for them is not quite the best one for the future. It is fitted to the past, like any other model.

The same mistake with averages is found everywhere. A river that is one meter deep on average can drown you. A server that is loaded at half of its capacity on average is overloaded at noon.

## Afterwards

<details>
<summary>Is the average result the same as the result for the average input?</summary>

Only if the function is a straight line. If it bends down, the average result is lower.

</details>

<details>
<summary>How do you estimate $E[f(X)]$ if you can draw examples of $X$?</summary>

Compute $f$ for each example, and take the mean.

</details>

<details>
<summary>Why does one compare several plans on the same random days?</summary>

Then luck is equal for all plans, and their differences show.

</details>
