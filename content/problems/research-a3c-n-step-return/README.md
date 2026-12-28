---
name: research-a3c-n-step-return
title: Trust the critic after one step, or after twenty? (n-step returns)
tags: [reinforcement-learning, research]
difficulty: Intermediate
---

## Statement

An [actor-critic](rl-actor-critic-basics) learns from a goal: what is this position worth? There are two ways to get one. One can play to the end and add up all rewards. That is right on average, and each single game says something else, since a hundred throws of dice are in it. Or one takes a single reward and asks the critic how good the next position is. That hardly varies, and it is as wrong as the critic.

In between lies: take $n$ rewards, and then ask the critic. For the step $t$, with the discount $\gamma$, this is

$$G_t = r_t + \gamma r_{t+1} + \dots + \gamma^{n-1} r_{t+n-1} + \gamma^n V(s_{t+n})$$

If the game ends on the way, nothing comes after it: no further rewards, and no critic. If the recording ends before $n$ steps are over, one takes the rewards that there are, and asks the critic about the position at the end of the recording.

Write `n_step_targets(rewards, values, done, gamma, n)`. It returns the goals for all steps, $(T,)$.

- `rewards`, $(T,)$: $r_t$ is what the step $t$ has brought.
- `values`, $(T + 1,)$: what the critic says about the position before each step, and about the one after the last.
- `done`, $(T,)$ of bool: whether the game has ended with this step. The next step then belongs to a new game.

### Example

Every step brings 1 on average, with a spread of 3. So with $\gamma = 0.9$ each position is worth 10. The critic says 5 everywhere, which is wrong.

```python
rng = np.random.default_rng(0)
rewards = rng.normal(1, 3, 100_000)
values, done = np.full(100_001, 5.0), np.zeros(100_000, bool)
for n in (1, 5, 20, 100):
    g = n_step_targets(rewards, values, done, 0.9, n)[:-100]
    print(f"n = {n:3}: mean {g.mean():5.2f}, spread {g.std():.2f}")

r, v = np.array([1.0, 2.0, 4.0, 8.0]), np.array([0.0, 0.0, 10.0, 20.0, 40.0])
print(n_step_targets(r, v, np.array([False, True, False, False]), 0.5, 2))
```

```text output
n =   1: mean  5.50, spread 3.00
n =   5: mean  7.04, spread 5.55
n =  20: mean  9.37, spread 6.81
n = 100: mean  9.97, spread 6.88
[ 2.  2. 18. 28.]
```

### Rules

- $n$ is at least 1, and can be larger than $T$.
- 100,000 steps with $n = 100$ should take about a second at most.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one round for each step ahead</summary>

$n$ rounds over whole arrays are faster than $T$ loops. In round $i$, each step $t$ that is still in its game gets $\gamma^i r_{t+i}$. What has to be remembered from round to round?

</details>

<details>
<summary>Hint 2: another way, from the back</summary>

A goal with $n$ steps is $r_t + \gamma \cdot (\text{goal with } n - 1 \text{ steps for } t + 1)$, and the goal with 0 steps is $V$. If the game has ended with step $t$, only $r_t$ is left.

</details>

## Theory

### Two kinds of wrong

The critic is off by $V - v = -5$ in the example. After $n$ steps this error counts only $\gamma^n$ times: with $n = 1$ the goals are too low by 4.5 on average, with $n = 20$ by 0.6. This is the *bias*.

Each reward adds its own noise, discounted. The variance grows with $n$, as $\sigma^2 (1 + \gamma^2 + \gamma^4 + \dots)$: from 3 to nearly 7 as a spread. This is the *variance*.

There is no best $n$ for all times. In the beginning the critic knows nothing, and larger $n$ help it to learn quickly. Later it is better than the dice, and small ones are enough.

### All at the same time

The method of the paper, A3C (Mnih and others, 2016), let 16 copies of the program play at once, each for 5 steps, and then learn from their goals. Steps that follow each other resemble each other, and 16 games at different places do not. That took the place of the large memory that Q-learning needs.

## Explanation

The solution uses the second hint. It begins with the values and takes one more step in each round. A step at which a game ends needs no special case in the loop, since `np.where` throws away what comes after it.

The end of a game and the end of a recording look alike and are different. At the end of a game nothing follows, and the value is 0. At the end of a recording the game goes on, and only our tape is over. If one treats the second like the first, the agent learns that all its games end soon.

[Generalized advantage estimation](rl-alignment-generalized-advantage-estimation) takes a mean over all $n$ at once, with weights that fall by the same factor each time. PPO uses that, also for language models.

## Afterwards

<details>
<summary>What does one gain and lose by looking n steps ahead before asking the critic?</summary>

Errors of the critic count less, since they are discounted n times. But n random rewards are in the goal, and so it varies more.

</details>

<details>
<summary>What is the difference between the end of a game and the end of a recording?</summary>

After the end of a game nothing comes, so the value there is 0. After the end of a recording the game goes on, and the critic is asked.

</details>
