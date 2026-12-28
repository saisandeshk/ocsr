---
name: research-dqn-td-target
title: Thirty pixels, a ball and a paddle (DQN)
tags: [reinforcement-learning, neural-networks, q-learning]
difficulty: Advanced
---

## Statement

[Q-learning](rl-alignment-tabular-q-learning) with a network in place of the table had been tried for years, and mostly fell apart. In 2013 and 2015, networks of one and the same design learned to play dozens of Atari games from the pixels. What was new was the care around it: learn from a [mixed store of old steps](rl-experience-replay-buffer), take the goals from a frozen copy, do not let a single large error pull too hard, and try a lot at first and less later.

You write what happens with one batch of $B$ steps. The network gives one value for each of $K$ actions, $(B, K)$.

- `exploration(step, start, end, decay_steps)` is the probability of a random action: `start` at step 0, on a straight line to `end` at step `decay_steps`, and `end` from there on.
- `targets(r, done, q_next, gamma)` returns the goals, $(B,)$: $y = r + \gamma\, (1 - \text{done}) \max_b q'_b$. `q_next` is $(B, K)$, the values at the next states.
- `dqn_step(net, frozen, batch, lr, gamma, clip)` takes one step downhill, in place. `batch` is the tuple `(x, a, r, x_next, done)`. The goals come from `frozen`. With the error $e = q_a - y$ of the action that was taken, the loss is the mean of

$$\ell(e) = \begin{cases} \frac{1}{2} e^2 & |e| \le c \\ c\,\big(|e| - \frac{1}{2} c\big) & |e| > c \end{cases} \qquad \frac{d\ell}{de} = \text{clip}(e, -c, c)$$

  with $c$ as `clip`. Return this mean loss from before the step as a `float`.

`forward` and `backward` come from [the small network](rl-nn-layers).

### Example

A ball falls through a picture of $6 \times 5$ pixels, and the paddle at the bottom goes left, stays or goes right. It catches the ball (1) or not ($-1$). `train` in the starter plays 4,000 steps, 5 for each game, and uses your three functions.

```python
print(show((4, 1, 2)))
for seed in range(4):
    net, results = train(4000, np.random.default_rng(seed))
    first, last = np.mean(results[:100]), np.mean(results[-100:])
    print(f"first games {first:+.2f}, last games {last:+.2f},", end=" ")
    print(f"without chance {caught(net)} of 5")
```

```text output
.....
....#
.....
.....
.....
..#..
first games -0.64, last games +0.14, without chance 4 of 5
first games -0.60, last games +0.66, without chance 5 of 5
first games -0.50, last games +0.78, without chance 5 of 5
first games -0.60, last games +0.46, without chance 5 of 5
```

Nobody has told the network what a ball is, or that the two bright pixels have to meet.

### Rules

- Only the output of the action that was taken gets a gradient. The other outputs of this row are not touched directly.
- `frozen` is never changed, and no gradient goes through it.
- `r`, `done` and `a` are arrays $(B,)$. `done` holds 0 and 1.

### Hints

<details>
<summary>Hint 1: one number from each row</summary>

`q[np.arange(B), a]` picks the value of the action that was taken in each row. The same index writes the slope into an array of zeros with the shape of `q`.

</details>

<details>
<summary>Hint 2: from the loss to the weights</summary>

`backward` wants the derivative of the loss with respect to all outputs, $(B, K)$. The loss is a mean over the batch, so do not forget $1/B$.

</details>

## Theory

### Four ways to fall apart, and what is done about them

**Steps in a row resemble each other.** While the ball falls on the left, all steps are about the left, and the network forgets the right. The [store](rl-experience-replay-buffer) mixes steps of many games.

**The goal moves with the guess.** A step for one state also changes the values of its neighbors, and the next state is a neighbor. So the goal runs away from the guess. The [frozen copy](rl-target-networks) keeps it still for a while.

**One error can be huge.** With the square, an error of 100 pulls a hundred times as hard as one of 1, and may destroy what was learned. From $c$ on, the loss grows only on a straight line, and the slope is never larger than $c$. This is the *Huber loss*.

**It has to try before it knows.** At first, the values are noise. A player who follows them sees always the same.

### Which of them does this game need?

Leave out one at a time, let 12 networks learn, and count how many of the 60 balls they catch in the end:

| | caught |
| --- | --- |
| everything | 57 |
| no frozen copy | 59 |
| no clipping | 59 |
| batches of the last 32 steps, no store | 54 |
| no exploration | 43 |

Exploration matters most, and the store a little. The copy and the clipping do nothing here. No wonder: a game has five steps, and no value is larger than 1, so nothing can run away. They were made for games of thousands of steps. Whether a part of a method is needed in *your* problem, you learn only by leaving it out.

## Explanation

`dqn_step` is [regression by gradient descent](linear-regression-gd-step) with goals that the network has made up itself, with a little truth in each: the reward. The truth enters at the end of the games, and moves one step towards the beginning whenever the copy is renewed.

The network has one *output* for each action, and does not take the action as an *input*. So one forward pass gives all values, and the maximum costs nothing more. That works as long as the actions can be listed. For a steering wheel, [another way](research-ddpg-critic-target) is needed.

The maximum in the goal picks what is too large by chance. [Double DQN](research-double-dqn-target) changes that with one line.

## Afterwards

<details>
<summary>What did DQN add to Q-learning with a network?</summary>

A store of old steps from which the batches are drawn, a frozen copy of the network for the goals, a limit for the pull of single errors, and much exploration that becomes less.

</details>

<details>
<summary>What does clipping the error do to the loss?</summary>

It turns the parabola into a straight line outside of the limit. The slope then stays the same however large the error is. That is the Huber loss.

</details>

<details>
<summary>Why does the network have one output for each action?</summary>

The goal and the choice need the largest value over all actions. With one output for each, a single forward pass gives them all.

</details>
