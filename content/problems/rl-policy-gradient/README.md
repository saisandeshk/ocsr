---
name: rl-policy-gradient
title: Which choice would have been better?
tags: [reinforcement-learning, gradients, linear-algebra]
difficulty: Advanced
---

## Statement

A player acts by chance: in each state, it takes each action with a certain probability. How should these probabilities change so that the player gets more reward in the long run? It looks hopeless, because a different choice changes where one gets to, and so everything after it. The *policy gradient theorem* says that one need not care: it is enough to know how often one is in each state, and how much better each action is than what one usually does there. For a small world, you can check that it is true.

There are $S$ states and $A$ actions, with `P` $(S, A, S)$ and `R` $(S, A)$ as in [planning](rl-alignment-value-iteration-mdp). The player has scores $\theta$, $(S, A)$, and takes the actions with $\pi(a \mid s) = \text{softmax}(\theta_s)_a$. It begins in state $s$ with the probability `start[s]`. The goal is the [discounted reward](rl-compute-discounted-return) that it gets on average.

- `values(theta, P, R, gamma)` returns the pair of $V$, $(S,)$, the value of each state for this player, and $Q$, $(S, A)$, the value of taking an action first and then playing on as before.
- `goal(theta, P, R, gamma, start)` returns the goal, $\sum_s \text{start}(s)\, V(s)$, as a `float`.
- `visits(theta, P, gamma, start)` returns $d$, $(S,)$: how often the player is in each state, with a visit after $k$ steps counted $\gamma^k$ times. It solves $d = \text{start} + \gamma\, P_\pi^\top d$, where $P_\pi(s, t) = \sum_a \pi(a \mid s) P(s, a, t)$.
- `gradient(theta, P, R, gamma, start)` returns the derivative of the goal with respect to every score, $(S, A)$:

$$\frac{\partial J}{\partial \theta_{sa}} = d(s)\; \pi(a \mid s)\, \big(Q(s, a) - V(s)\big)$$

### Example

Two states. In the first one, action 1 gives nothing now and leads to the second, where action 0 pays. The gradient sees through both steps.

```python
P = np.array([[[1.0, 0.0], [0.0, 1.0]], [[1.0, 0.0], [0.0, 1.0]]])
R = np.array([[1.0, 0.0], [5.0, 0.0]])
theta, start = np.zeros((2, 2)), np.array([1.0, 0.0])
print(gradient(theta, P, R, 0.9, start).round(2))
for _ in range(200):
    theta += 0.5 * gradient(theta, P, R, 0.9, start)
p = np.exp(theta) / np.exp(theta).sum(axis=1, keepdims=True)
print(p.round(2), round(goal(theta, P, R, 0.9, start), 1))
```

```text output
[[-1.1  1.1]
 [ 3.6 -3.6]]
[[0. 1.]
 [1. 0.]] 23.7
```

### Rules

- $0 \le \gamma < 1$. Scores can be 1,000 apart without an overflow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a player without choices</summary>

Once the probabilities of the actions are fixed, the world is one without any actions: $P_\pi$ with the shape $(S, S)$ and mean rewards $(S,)$. Its values solve a [system of equations](rl-expected-value-mdp).

</details>

<details>
<summary>Hint 2: two systems with the same matrix</summary>

$V$ solves $(1 - \gamma P_\pi) V = R_\pi$, and $d$ solves the same with the matrix turned around. Which index does a sum over $P^\top d$ run over?

</details>

## Theory

### Why the change of the visits drops out

Take the derivative of $V(s) = \sum_a \pi(a \mid s)\, Q(s, a)$. The product rule gives two parts: one with $\frac{\partial \pi}{\partial \theta}$ and one with $\frac{\partial Q}{\partial \theta}$. The second contains the derivative of $V$ in the *next* states, with a factor $\gamma$. Put the same formula in there, and again, and again. What collects in front of the first part is how often one gets into each state, discounted. That is $d$.

So the derivative of the visits never has to be computed. It is in there already, spread over the first parts of all later steps.

### What the bracket says

$Q(s, a) - V(s)$ is the *advantage*: how much better this action is than what the player does there on average. If all actions are equally good, nothing changes. The factor $\pi(a \mid s)$ belongs to the softmax. An action that is never taken cannot be learned.

## Explanation

In a real task, nobody knows $P$. But the formula can be *sampled*. Playing visits the states as often as $d$ says and takes the actions as often as $\pi$ says. So one plays, and for each step weighs $\nabla \ln \pi(a \mid s)$ with an estimate of the advantage. This is what [REINFORCE](rl-alignment-policy-gradient-loss) does for language models. The two factors that one does not know have disappeared into the playing.

Many programs leave out the $\gamma^k$ in the visits and weigh all steps the same. Strictly speaking, that is no longer the gradient of any goal, and it works better in practice.

The example converges slowly at the end: the more certain the player, the smaller $\pi(a \mid s)$ for the other actions, and with it the gradient.

## Afterwards

<details>
<summary>What does the policy gradient theorem say?</summary>

The gradient of the long-term reward is a sum over states and actions: how often the state is visited, times the probability of the action, times how much better it is than usual. How the visits change need not be known.

</details>

<details>
<summary>Why is the theorem so useful if the world is unknown?</summary>

Its sum can be estimated by playing: one gets into the states and takes the actions exactly as often as they count.

</details>
