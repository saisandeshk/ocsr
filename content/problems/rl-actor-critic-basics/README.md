---
name: rl-actor-critic-basics
title: One who acts, and one who judges (actor-critic)
tags: [reinforcement-learning, policy-gradient]
difficulty: Intermediate
---

## Statement

A player with no table of action values has only an inclination: a score for each action in each state, from which chance picks. After a move, should the score go up or down? The reward alone does not say it. In the middle of a corridor every step costs a little, the good ones too.

What helps is somebody who says whether things look better *now* than a moment ago. This is the *critic*. It keeps a guess $V(s)$ for the worth of each state, and after a step from $s$ to $t$ with the reward $r$ it reports its surprise

$$\delta = r + \gamma V(t) - V(s)$$

The critic learns from the surprise, and so does the *actor*, who keeps the scores $\theta$, $(S, A)$ and acts with $\pi(b \mid s) = \text{softmax}(\theta_s)_b$:

$$V(s) \leftarrow V(s) + \eta_c\, \delta \qquad\qquad \theta(s, b) \leftarrow \theta(s, b) + \eta_a\, \delta\, \Big(\mathbb{1}[b = a] - \pi(b \mid s)\Big) \quad \text{for all } b$$

After a good surprise, the action $a$ that was taken gets more probable, after a bad one less.

- `step(theta, V, s, a, r, t, done, lr_actor, lr_critic, gamma)` changes `theta`, $(S, A)$, and `V`, $(S,)$, in place after one step and returns $\delta$ as a `float`. If the step ended the game, $V(t)$ counts as 0.
- `learn(play, start, S, A, games, lr_actor, lr_critic, gamma, rng)` starts with zeros and plays so many games. `draw(theta[s], rng)` picks an action, and `play(s, a, rng)` makes the step and returns `(t, r, done)`. It returns `theta`, `V`, and a list with the number of steps of each game.

### Example

A corridor from 0 to 5, with a reward of 1 at the right end. A step costs 0.02, and one in five slips and goes the other way. Once with a critic, and once with one that never learns anything.

```python
for lr_critic in (0.1, 0.0):
    rng = np.random.default_rng(0)
    theta, V, steps = learn(corridor, 0, 6, 2, 300, 0.2, lr_critic, 0.95, rng)
    right = [round(float(softmax(row)[1]), 2) for row in theta[:5]]
    print("goes right:", right, " worth:", V[:5].round(2))
    print("steps at first:", np.mean(steps[:10]), " at last:", np.mean(steps[-50:]))
```

```text output
goes right: [0.88, 0.97, 0.96, 0.97, 0.96]  worth: [0.59 0.65 0.75 0.86 0.97]
steps at first: 13.3  at last: 8.4
goes right: [0.49, 0.52, 0.51, 0.47, 0.99]  worth: [0. 0. 0. 0. 0.]
steps at first: 13.3  at last: 23.84
```

Without a critic, only the last square is learned. Everywhere else, all steps cost the same, and nobody says that the reward has come closer. Other seeds give the same picture.

### Rules

- All of `step` uses the values from before the step: $\delta$ from the old $V$, and the probabilities from the old $\theta$.
- One call of `draw` and one of `play` for each step, in this order, and nothing else takes numbers from `rng`.
- `t` may be equal to `s`.

### Hints

<details>
<summary>Hint 1: which numbers does the actor change?</summary>

A whole row of `theta`, not one entry. The other actions go down when the one that was taken goes up. What is the sum of the changes over the row?

</details>

<details>
<summary>Hint 2: a row at once</summary>

`-softmax(theta[s])` is the change for all actions but one. For the action that was taken, add 1. Then multiply by $\eta_a \delta$.

</details>

## Theory

### Where the actor's rule comes from

The [policy gradient](rl-policy-gradient) says how to change the scores so that the player earns more: for each step, go in the direction $\nabla \ln \pi(a \mid s)$, as far as the action was better than what one usually does there. For a softmax, the derivative of $\ln \pi(a \mid s)$ with respect to the score of $b$ is $\mathbb{1}[b = a] - \pi(b \mid s)$.

"Better than usual" is the [advantage](rl-alignment-policy-gradient-loss) $Q(s, a) - V(s)$. Nobody knows it here. But if $V$ is right, the surprise has exactly this mean:

$$E[\delta \mid s, a] = E[r + \gamma V(t)] - V(s) = Q(s, a) - V(s)$$

So one step is enough for an honest, if noisy, estimate. One need not wait for the end of the game.

### Two learners who need each other

The critic judges the actor *as it is*. While the actor changes, the critic runs after it, and its judgments are about a player that no longer exists. The proofs that the two settle therefore let the critic learn faster than the actor.

On this short corridor it makes no difference: with steps of 3.0 for the actor and 0.1 for the critic, the player learns the way as well. It matters where a first impression can be wrong. An actor that becomes sure too early stops trying, and the critic never hears of anything else.

## Explanation

`step` computes $\delta$ and the probabilities first, and changes the tables after that. The order matters if `t` is `s`, as at the left wall: the critic must not judge the new state with a value that it has changed already.

With networks, the two tables become two heads of one network, and the two rules become two losses. The actor's is $-\delta \ln \pi(a \mid s)$, with $\delta$ taken as a fixed number, and the critic's is $\delta^2 / 2$, whose gradient goes only through $V(s)$. If you forget to fix $\delta$ in the first one, the critic is pushed to make the actor look good. In PyTorch, `delta.detach()` stands there.

[A3C](research-a3c-n-step-return) takes several real rewards before it asks the critic, and [GAE](rl-alignment-generalized-advantage-estimation) mixes all lengths.

## Afterwards

<details>
<summary>What do the actor and the critic each keep, and what do they learn from?</summary>

The actor keeps scores for the actions, from which it draws. The critic keeps a guess for the worth of each state. Both learn from the same number, the surprise: reward plus the worth of the next state, minus the worth of this one.

</details>

<details>
<summary>Why is the reward alone not enough for the actor?</summary>

Most steps bring the same small reward, whether they were good or not. Only the change of the worth shows that a step has brought the goal closer.

</details>

<details>
<summary>In the actor's loss, why is the surprise treated as a fixed number?</summary>

It is a judgment about the action. If the gradient went through it, the critic would change its values to make the judgment look better.

</details>
