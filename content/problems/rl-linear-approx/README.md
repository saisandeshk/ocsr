---
name: rl-linear-approx
title: Two numbers for a thousand places (linear TD)
tags: [reinforcement-learning, estimation, linear-models]
difficulty: Intermediate
---

## Statement

A [table](research-gae-td-residuals) has one number for each place. What it learns about place 500, it does not know about place 501. With a thousand places this is slow, and with the positions of a robot arm it is hopeless, since no position ever comes twice.

But neighbors are often worth about the same. So describe each place by a few numbers, its *features* $x$, $(K,)$, and let the worth be a weighted sum of them, $V(s) = w \cdot x(s)$. Now each step changes weights that all places share.

After a step with the reward $r$ from a place with the features $x$ to one with $x'$, the weights move by

$$w \leftarrow w + \alpha\, \underbrace{\big(r + \gamma\, w \cdot x' - w \cdot x\big)}_{\text{surprise}}\; x$$

- `linear_td_update(w, phi, reward, next_phi, gamma, alpha)` returns the new weights, $(K,)$. `phi` is $x$, and `next_phi` is $x'$, or zeros if the step ended the game.
- `learn_weights(steps, features, gamma, alpha)` starts with $w = 0$ and goes through the steps in order. A step is a tuple `(s, r, t)` with the numbers of both places, and `t` is `None` at the end of a game. `features` is $(S, K)$, with a row for each place. Return $w$.

### Example

A thousand places in a row. A walk begins in the middle and jumps up to 100 places to either side. Off the left end it gets $-1$, off the right end 1. `truth()` knows the exact values. One learner has a table: 1,000 features, and each place has its own. The other one has two: the number 1, and how far to the right the place is.

Each learns from five runs, and the error is the root of the mean square over all places.

```python
place, worth = np.arange(1000) / 1000, truth()
table, line = np.eye(1000), np.stack([np.ones(1000), place], axis=1)
for games in (100, 300, 1000):
    runs = [walks(games, np.random.default_rng(seed)) for seed in range(5)]
    for name, x, alpha in (("table", table, 0.5), ("line", line, 0.05)):
        guesses = [x @ learn_weights(steps, x, 1.0, alpha) for steps in runs]
        off = [np.sqrt(np.mean((guess - worth) ** 2)) for guess in guesses]
        print(f"{games:4} games, {name:5}: {np.mean(off):.2f} off", end="")
        print(f"  (from {min(off):.2f} to {max(off):.2f})")
```

```text output
 100 games, table: 0.48 off  (from 0.48 to 0.49)
 100 games, line : 0.27 off  (from 0.21 to 0.38)
 300 games, table: 0.37 off  (from 0.37 to 0.37)
 300 games, line : 0.11 off  (from 0.04 to 0.15)
1000 games, table: 0.13 off  (from 0.13 to 0.14)
1000 games, line : 0.11 off  (from 0.02 to 0.34)
```

The line knows after 300 games what the table knows only after 1,000. But look at the range: the line does not come to rest.

### Rules

- Every step sees the weights that the step before it has left.
- Nothing that is passed in is changed, `w` neither.

### Hints

<details>
<summary>Hint 1: what is a table here?</summary>

If place 3 has the features `[0, 0, 0, 1, 0, …]`, then $w \cdot x$ is $w_3$, and the rule changes only $w_3$. It is the rule for a table.

</details>

<details>
<summary>Hint 2: after the end</summary>

Zeros as the next features make $w \cdot x'$ zero, whatever $w$ is. So the end of a game needs no case of its own in the update.

</details>

## Theory

### Which way the weights go

For the error $\frac{1}{2}(\text{target} - w \cdot x)^2$ with a fixed target, the gradient with respect to $w$ is $-(\text{target} - w \cdot x)\, x$. One step downhill is the rule above. A weight moves in proportion to its feature: a feature that is 0 here had no part in the guess, and is not blamed for it.

The target contains $w$ as well, and the rule acts as if it did not. That is on purpose, and [has reasons](rl-nn-layers).

### Two ways to be off

Two numbers make a straight line. If the true values bend, the best line is still wrong, and more games do not help. Here the truth is nearly straight, and the best line is off by only 0.003. A table can represent everything, and needs visits to each place.

But the example stays far above 0.003. The rest is a swing. Each game ends with a big surprise, up or down, and with a fixed $\alpha$ each one pulls the whole line along. After a few wins in a row it lies too high everywhere. So the error of one run at one moment says little: it depends on how the last games ended.

A smaller $\alpha$ swings less and takes longer to arrive. The mean of the weights over the second half of the steps does better. In ten runs of 1,000 games, it brings the mean error from 0.12 to 0.06, and the largest from 0.34 to 0.09.

## Explanation

The loop is the one for a table. Only the reading, `w @ x`, and the writing, a multiple of `x`, have changed.

The step size belongs to the features. The surprise shrinks by the factor $1 - \alpha \lVert x \rVert^2$ at the place itself. So $\alpha$ has to stay well below $1/\lVert x \rVert^2$. With `np.arange(1000)` as a feature, and not divided by 1,000, that would be $10^{-6}$, and the constant feature would then never learn. Bring all features to about the same size first.

If the steps come from the player whose worth is asked for, and $\alpha$ shrinks slowly enough, the method is proved to settle, near the best that the features allow. If they come from another player, [it can explode](rl-target-networks).

## Afterwards

<details>
<summary>What does one gain by describing states with features, and what does one lose?</summary>

A step teaches something about all states with similar features, so far fewer steps are needed. But values that no weighted sum of the features can give are never learned.

</details>

<details>
<summary>The error rises from one evaluation to the next. Has the learner got worse?</summary>

Not necessarily. With a fixed step size the weights swing around their goal for as long as one goes on. Compare several runs, or the mean of the weights over many steps, before you judge.

</details>

<details>
<summary>How does the size of the features limit the step size?</summary>

A step changes the guess at its own place by the step size times the squared length of the features. If this product is above 2, each step makes the error larger.

</details>
