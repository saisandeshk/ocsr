---
name: problem-21-map-bernoulli-estimate
title: Three reviews, all of them good
tags: [math, statistics, bayes, ranking]
difficulty: Intermediate
---

## Statement

One shop has 3 reviews, all good. Another has 480 good ones out of 500. Sorted by the share of good reviews, the first shop comes out on top, with 100%. Nobody would bet on it. Three reviews say little, and one knows something about shops before reading any: most of them are fairly good, and hardly any is perfect.

Say this knowledge as reviews that have never been written: every shop starts with $a - 1$ good and $b - 1$ bad ones. Then the best estimate of the true share is

$$\hat\theta = \frac{\text{good} + a - 1}{\text{good} + \text{bad} + a + b - 2}$$

It is called the *maximum a posteriori* or MAP estimate: the most probable value of $\theta$, given the reviews *and* what one knew before.

Write two functions. `good` and `bad` are $(N,)$, the counts for each shop. `a` and `b` are numbers above 1.

`map_estimate(good, bad, a, b)` returns $\hat\theta$ for each shop, $(N,)$.

`best_first(good, bad, a, b)` returns the numbers of the shops, $(N,)$, from the highest estimate to the lowest.

### Example

With 4 good and 1 bad review for everybody to start with, the shop with three reviews falls to the last place.

```python
good, bad = np.array([3, 96, 480]), np.array([0, 4, 20])
print((good / (good + bad)).round(3))
print(map_estimate(good, bad, a=5, b=2).round(3))
print(best_first(good, bad, a=5, b=2))
```

```text output
[1.   0.96 0.96]
[0.875 0.952 0.958]
[2 1 0]
```

### Rules

- A shop without any review gets the estimate that comes from `a` and `b` alone.
- For equal estimates, the shop with the smaller number comes first.
- `a` and `b` need not be whole numbers. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: ordering</summary>

`np.argsort` sorts upwards. If you turn its result around, what happens to shops with equal estimates? How else can one get the largest first?

</details>

## Theory

### Where the invented reviews come from

If the true share is $\theta$, the probability of $g$ good and $s$ bad reviews in a given order is $\theta^g (1 - \theta)^s$. What one knows before is written as a density over $\theta$. A handy family is the *Beta distribution*, proportional to $\theta^{a-1} (1-\theta)^{b-1}$. By [Bayes' theorem](math-conditional-probability-bayes), the density after the reviews is proportional to the product:

$$\theta^{g + a - 1}\, (1 - \theta)^{s + b - 1}$$

It has the same form as the likelihood of $g + a - 1$ good and $s + b - 1$ bad reviews. So the prior acts exactly like reviews.

To find the highest point, take the logarithm and set its derivative to zero. With $G = g + a - 1$ and $S = s + b - 1$:

$$\frac{G}{\theta} - \frac{S}{1 - \theta} = 0 \quad\Longrightarrow\quad \theta = \frac{G}{G + S}$$

### What many reviews do

Write $M = a + b - 2$ for the number of invented reviews and $n$ for the number of real ones. The estimate is a mixture of the prior's guess and the share that was seen, in the ratio $M : n$. With 3 real reviews against 5 invented ones, the prior weighs more. With 500 against 5, one hardly sees it.

## Explanation

With $a = b = 1$, nothing is known before, and the estimate is the plain share: maximum likelihood is MAP with a flat prior.

Where do $a$ and $b$ come from? From all shops together. Take the mean share of all as the guess, and choose $M$ as the number of reviews from which on you would start to believe a shop. Lists of the best films work this way.

The same idea has many names. Adding one to every count in a [language model](lm-laplace-smoothing) keeps a pair of words that was never seen from getting the probability 0. A penalty on large weights in regression is a prior that says "weights are small", and [ridge regression](regularized-linear-models-normal-equation) is its MAP estimate.

The *mean* of the density after the reviews is another good estimate, $\frac{g + a}{n + a + b}$. For small counts the two differ. For large ones they do not.

Neither of them says how unsure one is. To be careful, one can sort by the lower end of an interval instead.

## Afterwards

<details>
<summary>What does a MAP estimate maximize?</summary>

The likelihood of the data times the prior density of the parameter.

</details>

<details>
<summary>What do $a - 1$ and $b - 1$ in a Beta prior stand for?</summary>

For successes and failures that count as if one had seen them before the data.

</details>

<details>
<summary>When do maximum likelihood and MAP agree?</summary>

With a flat prior, and nearly so with very many data.

</details>
