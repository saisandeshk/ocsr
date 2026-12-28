---
name: rl-feature-engineering
title: Curves made of waves (Fourier features)
tags: [reinforcement-learning, estimation, features]
difficulty: Intermediate
---

## Statement

A weighted sum of features can only say what the features allow. If a state is described by its position alone, the sum is a line, and no amount of practice bends it. If the middle of the room is the worst place, the line says that all places are alike.

So give it curves to add up. Cosine waves do well for almost anything smooth: a slow one for the rough shape, faster ones for the details. First bring each of the $D$ numbers of a state to $x_j = (s_j - \text{low}_j) / (\text{high}_j - \text{low}_j)$, between 0 and 1. Then every feature is a wave with whole numbers $c$ as its *frequencies*:

$$\phi_c(x) = \cos\big(\pi\, (c_1 x_1 + \dots + c_D x_D)\big) \qquad c \in \{0, 1, \dots, n\}^D$$

The number $n$ is the *order*. The frequency 0 gives the constant 1.

- `frequencies(order, dims)` returns all $K = (n + 1)^D$ combinations as integers, $(K, D)$, sorted, with the last column changing fastest: for order 1 and two numbers `[[0, 0], [0, 1], [1, 0], [1, 1]]`.
- `wave_features(states, low, high, order)` returns the features, $(N, K)$, in the order of `frequencies`. `states` is $(N, D)$, `low` and `high` are $(D,)$.

### Example

A walk over 50 places ends as soon as it leaves them on either side, and each step costs 0.01. So the middle is the most expensive place. [Linear TD](rl-linear-approx) learns from five runs of 500 games, with waves up to the order 1, 2 and 4.

```python
places, truth, show = np.arange(50.0)[:, None], cost(), [0, 12, 25, 37, 49]
runs = [strolls(500, np.random.default_rng(seed)) for seed in range(5)]
off = lambda guess: np.sqrt(np.mean((guess - truth) ** 2))
print("truth  ", truth[show].round(2))
for order in (1, 2, 4):
    x = wave_features(places, np.array([0.0]), np.array([49.0]), order)
    guesses = np.array([x @ learn_weights(steps, x, 1.0, 0.02) for steps in runs])
    best = x @ np.linalg.lstsq(x, truth, rcond=None)[0]
    print("order", order, guesses.mean(axis=0)[show].round(2), end=" ")
    print(f"{np.mean([off(g) for g in guesses]):.2f} off, at best {off(best):.2f}")
```

```text output
truth   [-0.12 -0.5  -0.65 -0.5  -0.12]
order 1 [-0.44 -0.44 -0.45 -0.46 -0.46] 0.17 off, at best 0.17
order 2 [-0.23 -0.43 -0.64 -0.46 -0.28] 0.07 off, at best 0.05
order 4 [-0.17 -0.47 -0.62 -0.5  -0.19] 0.06 off, at best 0.02
```

The slowest wave goes down from left to right. It can say no more about an arch than a line can. The second one goes down and up again, and the arch is there.

### Rules

- A state outside of `low` and `high` is not cut off. The waves go on.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: all combinations</summary>

`itertools.product` with `repeat=dims` gives them in the order that is asked for.

</details>

<details>
<summary>Hint 2: all waves of all states at once</summary>

Inside the cosine stands a sum over $j$ of $x_j c_j$, for each state and each combination. That is a product of two matrices, $(N, D)$ and $(D, K)$.

</details>

## Theory

### Why cosines are enough

On the interval from 0 to 1, let $t = \cos(\pi x)$. While $x$ goes from 0 to 1, $t$ goes from 1 to $-1$ without turning back. So each curve over $x$ is also a curve over $t$. And $\cos(k \pi x)$ is a polynomial of degree $k$ in $t$, for example

$$\cos(2\pi x) = 2t^2 - 1$$

A sum of waves up to the order $n$ is therefore the same as a polynomial of degree $n$ in $t$. Polynomials come as close as you like to every continuous curve on an interval. So the waves do as well, if the order is high enough.

The waves have the frequencies $\pi, 2\pi, 3\pi$ and not $2\pi, 4\pi, 6\pi$. With the latter, all features would be equal at both ends, and the left wall would be worth as much as the right one, whatever one learns.

### Two numbers that belong together

One can also give each number its own waves, and leave out all mixed ones, as $\cos(\pi(x_1 + x_2))$. Then the worth is a sum of two curves, $f(x_1) + g(x_2)$. That cannot say "being fast is good only near the goal", since the gain from being fast is the same everywhere.

For the function $x_1 x_2$ and the order 3, the best fit is off by 0.09 with the 7 separate waves, and by 0.02 with all 16. The price is the number of combinations. A state with four numbers has $6^4 = 1296$ features at the order 5.

## Explanation

The learner has not changed at all. It still adds up weights times features, and its guess is still linear *in the weights*. Only the features bend.

In the example, look at the two errors in a row. At the order 1, the learned one is as bad as the best possible one: here only other features help. At the order 4 there is a gap, and it comes from the learner: with 2,000 games and a step size of 0.005 it gets down to 0.04.

Waves reach over the whole range. So each step changes the guess everywhere, and a sharp edge in the true values leaves ripples far away from it. Where the values jump, features that are [only near](rl-rbf-features) or [only on one tile](rl-tile-coding) do better.

Networks do the same work the other way around: they [learn their features](rl-nn-layers).

## Afterwards

<details>
<summary>In what sense is a curved value function still linear?</summary>

It is linear in the weights: a weighted sum of fixed features. The features themselves may bend as they like.

</details>

<details>
<summary>The learned values are off. How do you find out whether the features or the learner are to blame?</summary>

If you know the true values, fit the features to them directly with least squares. If that fit is off as well, the features cannot say it. If it is much better than what was learned, the learner needs more games, and smaller steps towards the end.

</details>

<details>
<summary>Why do mixed features matter if a state has two numbers?</summary>

Without them, the effect of one number is the same whatever the other one is. Mixed features can say that something is good only together with something else.

</details>
