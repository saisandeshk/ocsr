---
name: research-double-dqn-target
title: One network chooses, the other one judges (double DQN)
tags: [reinforcement-learning, neural-networks, q-learning]
difficulty: Intermediate
---

## Statement

[DQN](research-dqn-td-target) takes the largest value of the next state as its goal. All values are a little wrong, and the largest of them is mostly one that is wrong upwards. So the goals are too high, and with every round a little more. [Two tables](rl-double-q-learning) help against it: one says which action is best, the other says what it is worth.

DQN has two networks already, the one that learns, $q$, and its frozen copy, $q^-$. *Double DQN* gives them the two roles:

$$y = r + \gamma\, (1 - \text{done})\; q^-\big(s',\, \arg\max_b q(s', b)\big)$$

For a batch of $B$ next states with $K$ actions, `next_net` and `next_frozen` are the values of the two networks, $(B, K)$.

- `double_targets(r, done, next_net, next_frozen, gamma)` returns the goals $y$, $(B,)$. `r` and `done` are $(B,)$.
- `gap(next_net, next_frozen)` returns, as a `float`, by how much the values at the next states would be higher in plain DQN: the mean over the batch of $\max_b q^-_b$ minus the value that double DQN takes.

### Example

All actions are worth 0, and both networks are wrong by a random amount of size 1. But the copy was the network itself a moment ago, so their errors resemble each other. `alike` says how much: 0 for errors that have nothing to do with each other, 1 for the same ones.

```python
rng, B = np.random.default_rng(0), 50_000
zero = np.zeros(B)
print("alike     0.0   0.5   0.9   1.0   plain")
for K in (2, 10, 100):
    frozen, other = rng.normal(size=(2, B, K))
    line = f"K = {K:3} "
    for alike in (0.0, 0.5, 0.9, 1.0):
        net = alike * frozen + np.sqrt(1 - alike**2) * other
        line += f" {double_targets(zero, zero, net, frozen, 1.0).mean():5.2f}"
    print(line, f"  {frozen.max(axis=1).mean():5.2f}")
```

```text output
alike     0.0   0.5   0.9   1.0   plain
K =   2  -0.00  0.28  0.51  0.56    0.56
K =  10   0.00  0.78  1.39  1.54    1.54
K = 100   0.01  1.25  2.26  2.51    2.51
```

The truth is 0 everywhere. The more actions, the more plain DQN promises. Double DQN helps as far as its two networks differ.

### Rules

- If several actions are equally good for the choosing network, the first one counts.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one place from each row</summary>

`next_net.argmax(axis=1)` gives one column for each row. With `np.arange(B)` as the rows, you can read these places in the other array.

</details>

<details>
<summary>Hint 2: can the gap be negative?</summary>

The largest value of a row is never smaller than any other one of this row. Whatever the choosing network says, the difference is at least 0.

</details>

## Theory

### How much is left

Let the errors of the two networks for an action be $\epsilon$ and $\epsilon^-$, both normal with the size $\sigma$ and with the correlation $\rho$. If you know that $\epsilon$ has the value $e$, then $\epsilon^-$ is $\rho e$ on average. The chosen action has the largest of $K$ errors $\epsilon$, on average $m_K \sigma$, with $m_2 = 0.56$, $m_{10} = 1.54$ and $m_{100} = 2.51$. So the judge is wrong upwards by

$$E[\epsilon^-_{\text{chosen}}] = \rho\, m_K\, \sigma$$

Plain DQN has the same formula with $\rho = 1$: there, one network chooses and judges.

That is the difference to the two tables of double Q-learning. Those learn from different steps, so $\rho$ is near 0. The frozen copy is an old version of the network, and shares most of its errors. Double DQN is thus a cheap improvement and no cure. It costs nothing, since both networks are there anyway.

## Explanation

Only one line differs from DQN: `argmax` of the one, and then a look into the other, in place of `max`. Mind which is which. If the frozen one chooses and the learning one judges, the goal moves with every step again, and the [copy](rl-target-networks) has lost its purpose.

Too high would do no harm if all values were too high by the same amount: the best action would stay the best. But the amount depends on how uncertain a state is. States that were seldom visited promise the most, and the player goes there.

`gap` is worth a line in every log. If it grows, the network is getting less sure of its best action, or the copy is getting old.

Methods for [actions without a list](research-ddpg-critic-target) later took another way: two networks learn side by side, and the smaller of their two values is the goal.

## Afterwards

<details>
<summary>In double DQN, which network chooses the action, and which one gives its value?</summary>

The network that learns chooses the action. The frozen copy says what this action is worth.

</details>

<details>
<summary>Why does the maximum over estimated values come out too high?</summary>

Among several values with random errors, the largest is mostly one whose error points upwards. The more actions there are and the larger the errors, the more this adds.

</details>

<details>
<summary>Why is double DQN only a partial cure?</summary>

The copy is an earlier version of the network, so both make similar mistakes. An action that one of them holds to be too good looks too good to the other one as well.

</details>
