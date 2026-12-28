---
name: rl-cartpole-control
title: A pole that four numbers can balance (cross-entropy method)
tags: [reinforcement-learning, control]
difficulty: Intermediate
---

## Statement

A pole stands on a cart, and the cart can only be pushed to the left or to the right. That is the first exercise of nearly every course on learning by reward, and people solve it with large networks and complicated methods. It also works like this: multiply the four numbers of the state, place, speed, angle and angular speed, with four weights. If the sum is positive, push to the right, otherwise to the left. One only has to find the four weights.

The *cross-entropy method* finds them without any gradient. Draw twenty sets of weights from a normal distribution. Try them all. Keep the five best, and draw the next twenty around those:

1. $w_i = \mu + \sigma \cdot \varepsilon_i$ for $i = 1 \dots n$, with $\varepsilon_i$ from a standard normal distribution.
2. Of the `keep` best ones, take the mean and the standard deviation of each weight as the new $\mu$ and $\sigma$, and add 0.02 to $\sigma$.

Write two functions. `score(W)` gets an array of weights, $(n, D)$, and returns how good each row is, $(n,)$.

- `improve(score, mean, std, n, keep, rng)` does one round and returns the new mean and the new standard deviation, $(D,)$ each. Draw with `rng.normal(size=(n, D))`.
- `search(score, D, rounds, n, keep, rng)` begins with zeros for the mean and ones for the standard deviation, does so many rounds, and returns the mean.

### Example

`balance(W, seed)` is given. It says for how many steps each set of weights keeps the pole up, at most 500.

```python
rng = np.random.default_rng(1)
drawn = balance(rng.normal(size=(1000, 4)), seed=5)
print("1000 at random: median", np.median(drawn),
      " with 500:", np.sum(drawn == 500))

attempts = []
def score(W):
    attempts.append(len(W))
    return balance(W, seed=len(attempts))

w = search(score, 4, rounds=8, n=20, keep=5, rng=rng)
print("found with", sum(attempts), "attempts:", w.round(1))
new = [int(balance(w[None], seed)[0]) for seed in range(50, 60)]
print("on 10 new starts:", new)
```

```text output
1000 at random: median 8.0  with 500: 33
found with 160 attempts: [0.  0.4 1.7 1.5]
on 10 new starts: [500, 500, 500, 500, 500, 500, 500, 500, 500, 500]
```

### Rules

- The standard deviation of the best ones is that with division by `keep`, as in `np.std`.
- Of several equally good ones, those that come first are kept.
- `score` is called once in each round. `mean` and `std` are not changed.

### Hints

<details>
<summary>Hint 1: the best first</summary>

`np.argsort(-scores, kind="stable")[:keep]` has the numbers of the best ones, and equal ones stay in their order.

</details>

## Theory

### Why it moves toward the good ones

The cloud of weights is a guess about where good ones are. The best five of twenty tell in which direction the guess was too timid, and where it was too wide. The mean moves toward them, and the spread shrinks in all directions in which they agree. In directions that do not matter they disagree, and there the spread stays.

The 0.02 keeps the cloud from shrinking to a point too early. Without it, five lucky ones that are close to each other could end the search at a mediocre place.

### What it needs, and what it does not

It needs a number at the end of each attempt, and nothing else: no gradient, no model of the cart, no reward for each step. So it also works if the score has jumps. It gets into trouble with many weights. With 4, twenty attempts are plenty. With a million, they show nearly nothing of all the directions there are.

## Explanation

Of 1,000 sets of random weights, some 30 already keep the pole up for all 500 steps. So this famous task can be solved by trying things at random. In 2018, two groups showed that such simple searches keep up with large networks also on walking robots, which was a surprise. Before one reaches for a large method, it is worth a look at what the small one can do.

The weights that were found make sense. The angle and its speed have large positive ones: if the pole falls to the right, push to the right. The speed of the cart counts a little as well, and that keeps it from running off.

The name comes from the theory: the new distribution is the one that is closest to the best ones, measured with the cross-entropy. For normal distributions, that is the one with their mean and spread.

## Afterwards

<details>
<summary>How does the cross-entropy method find good parameters without a gradient?</summary>

It draws many from a normal distribution, keeps the best, and draws the next ones around those. The cloud moves toward the good ones and shrinks.

</details>

<details>
<summary>When is such a search a good choice, and when not?</summary>

With few parameters and only a score at the end, it is. With very many parameters, a few attempts say too little, and one needs gradients.

</details>
