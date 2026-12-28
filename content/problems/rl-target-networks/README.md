---
name: rl-target-networks
title: A goal that stands still for a while (target networks)
tags: [reinforcement-learning, neural-networks, stability]
difficulty: Intermediate
---

## Statement

A learner that builds guesses on guesses chases its own goal. It moves a guess towards the goal, and since both hang on the same weights, the goal moves too. If the goal moves further than the guess, the learner never arrives, and the values explode.

The remedy is a second set of weights, the *target network*. All goals come from it, and it stands still while the first one learns. From time to time it gets closer to the first one, for each array of weights:

$$\theta^- \leftarrow \theta^- + \tau\, (\theta - \theta^-)$$

With $\tau = 1$, it is a plain copy, made every few hundred steps (a *hard* update). With a small $\tau$, it follows slowly in every step (a *soft* update).

- `follow(frozen, net, tau)` does this in place for two lists of arrays.
- `learn(x, x_next, r, gamma, lr, steps, every, tau)` learns values that are linear, $V(s) = w \cdot x(s)$, from $S$ states at once. `x` and `x_next` are $(S, K)$, the features of the states and of the ones that follow, and `r` is $(S,)$. Weights and frozen weights begin at 0. Before step $n = 0, 1, \dots$, call `follow` if $n$ is a multiple of `every`. Then take one step

$$w \leftarrow w + \frac{\eta}{S} \sum_i \big(r_i + \gamma\, w^- \cdot x'_i - w \cdot x_i\big)\, x_i$$

  Return the values of all states after each step, $(\text{steps}, S)$.

### Example

Two states with the features $(1, 1)$ and $(3, 2)$. From both, one goes to the second state and gets 1. So with $\gamma = 0.9$, both are worth 10. There is no chance in it, and two weights can represent any two values.

```python
x, x_next = np.array([[1.0, 1.0], [3.0, 2.0]]), np.array([[3.0, 2.0], [3.0, 2.0]])
kinds = ((1, 1.0), (10, 1.0), (100, 1.0), (500, 1.0), (1, 0.1), (1, 0.01))
print("off after steps        100    1,000   10,000")
for every, tau in kinds:
    V = learn(x, x_next, np.ones(2), 0.9, 0.05, 10_000, every, tau)
    off = np.abs(V[[99, 999, 9999]] - 10).max(axis=1)
    print(f"every {every:3}, tau {tau:4}", *(f"{o:8.2g}" for o in off))
```

```text output
off after steps        100    1,000   10,000
every   1, tau  1.0  2.5e+02  1.4e+13 1.4e+120
every  10, tau  1.0      6.7  1.3e+03  6.7e+15
every 100, tau  1.0      9.5      2.1     0.16
every 500, tau  1.0      9.5      8.3     0.84
every   1, tau  0.1      5.6    6e+02  5.1e+12
every   1, tau 0.01      8.9      2.4     0.17
```

The first line is learning without a copy. A copy that is too young does not help, and one that is too old makes learning slow.

### Rules

- `follow` changes `frozen` in place and leaves `net` as it is. Later changes of `net` do not reach `frozen`.
- Nothing that is passed to `learn` is changed.

### Hints

<details>
<summary>Hint 1: a copy, and not a second name</summary>

`frozen = net` gives the same arrays a second name, and every step moves both. What has to be done to an array so that its content changes, but not the array it is?

</details>

<details>
<summary>Hint 2: all states at once</summary>

The errors of all states are a vector $(S,)$. The sum of each error times its row of features is a product of `x.T` with this vector.

</details>

## Theory

### Why it explodes without a copy

Look at a step for the first state alone. Let its error be $\delta$. The weights change by $\eta \delta \cdot (1, 1)$. The guess for this state rises by $\eta \delta \cdot (1 \cdot 1 + 1 \cdot 1) = 2\, \eta \delta$. The goal contains the second state, and $\gamma V$ of it rises by $0.9\, \eta \delta \cdot (3 + 2) = 4.5\, \eta \delta$. So the goal runs away more than twice as fast as the guess follows, and the error grows with every step.

A step for the second state does pull its own guess back. But both states are taught equally often, although a player who walks through this world would be in the second one nearly all the time. This is the danger with a store of old steps: how often a state is *taught* no longer fits how often it is *reached*. Three things have to come together for it: goals that are built on guesses, states that share weights, and steps that do not come from the player itself. DQN has all three.

### Why it converges with one

While the copy stands still, the goals are fixed numbers, and the learner has an ordinary regression to do. If it gets done, each value becomes $1 + 0.9\, V^-$, and the error shrinks to 0.9 of what it was with each copy. That is the [plan of a known world](rl-alignment-value-iteration-mdp), one round for each copy.

After 100 steps the regression is not quite done in the example, but far enough. If the next copy comes much earlier, it has hardly begun, and one is close to the first case again. If it comes too late, one waits with a finished regression.

## Explanation

The two kinds do about the same. A soft update with $\tau = 0.01$ looks back over about $1/\tau = 100$ steps, and behaves like a copy every 100 steps. Hard ones are common for lists of actions, as in [DQN](research-dqn-td-target), soft ones for [actions without a list](research-ddpg-critic-target).

It is a remedy, and no guarantee. Take one weight, two states with the features 1 and 2, no rewards, and teach only the first state. Then the finished regression gives $w = \gamma \cdot 2 w^-$. With $\gamma = 0.9$, each copy makes the weight 1.8 times as large, however rarely one copies. Here the features cannot represent the goals of both states, and standing still does not help against that.

## Afterwards

<details>
<summary>What does a target network do?</summary>

It gives the goals, and is changed only from time to time or very slowly. So the goals stand still while the network learns, and do not run away from it.

</details>

<details>
<summary>What are hard and soft updates?</summary>

Hard: the whole network is copied every so many steps. Soft: after every step, the copy moves by a small part of the way towards the network. A part of 0.01 behaves about like a copy every 100 steps.

</details>

<details>
<summary>Which three things together can make the values explode?</summary>

Goals that are built on one's own guesses, states that share weights, and learning from steps that do not come up as often as the player itself would meet them.

</details>
