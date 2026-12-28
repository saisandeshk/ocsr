---
name: rl-compute-discounted-return
title: What is a reward in ten steps worth?
tags: [reinforcement-learning, sums]
difficulty: Beginner
---

## Statement

A player who can get 10 points now or 11 points in an hour has to decide. In reinforcement learning, one says it with a number: a reward that comes $k$ steps later counts only $\gamma^k$ times as much, with a *discount* $\gamma$ between 0 and 1. What a moment is worth is the sum of everything that comes from then on, each reward with its discount:

$$G_t = r_t + \gamma\, r_{t+1} + \gamma^2\, r_{t+2} + \dots$$

- `returns(rewards, gamma)` gets the rewards of one game, $(T,)$, and returns $G_t$ for every step, $(T,)$.
- `forever(reward, gamma)` returns what the same reward in every step is worth, without an end, for $\gamma < 1$.
- `horizon(gamma, share=0.5)` returns after how many steps a reward counts less than this share for the first time, an `int`.

### Example

A game with a reward at its end. The last lines show how far each discount looks ahead.

```python
print(returns(np.array([0.0, 0.0, 0.0, 8.0]), gamma=0.5))
print(returns(np.array([1.0, 1.0, 1.0, 1.0]), gamma=1.0))
for gamma in (0.9, 0.99, 0.999):
    half, hundredth = horizon(gamma), horizon(gamma, share=0.01)
    print(f"{gamma}: worth {forever(1.0, gamma):.0f}, {half} and {hundredth} steps")
```

```text output
[1. 2. 4. 8.]
[4. 3. 2. 1.]
0.9: worth 10, 7 and 44 steps
0.99: worth 100, 69 and 459 steps
0.999: worth 1000, 693 and 4603 steps
```

### Rules

- One pass over the rewards is enough. A test has a million of them.
- `rewards` may hold whole numbers, and there is at least one. It is not changed.
- In `horizon`, $0 < \gamma < 1$ and $0 < \text{share} < 1$. Counting *less* than the share means strictly less.

### Hints

<details>
<summary>Hint 1: from the end</summary>

What is $G$ at the last step? And how do you get $G_t$ if you know $G_{t+1}$ already?

</details>

<details>
<summary>Hint 2: a sum without an end</summary>

Let $G$ be the value of a reward $r$ in every step. After the first one, the rest looks exactly like the whole, only one step later. That is an equation with one unknown.

</details>

## Theory

### The one equation behind it all

Take $\gamma$ out of all terms but the first:

$$G_t = r_t + \gamma\,(r_{t+1} + \gamma\, r_{t+2} + \dots) = r_t + \gamma\, G_{t+1}$$

What a moment is worth is the reward now, plus the discounted worth of the next moment. Nearly all of reinforcement learning is built on this line. With it, all returns of a game take one addition and one multiplication each. Computed from the definition, a game with a million steps would need half a trillion.

### What the discount means

With the same reward in every step, $G = r + \gamma G$, so $G = \frac{r}{1 - \gamma}$. For $\gamma = 0.99$, that is a hundred times the reward. In this sense, a player with $\gamma = 0.99$ looks about 100 steps ahead.

There are three ways to read it. A reward now is more certain than one later. Or the game ends in each step with the probability $1 - \gamma$, and $G$ is the average sum. Or it is a trick that keeps infinite sums finite.

## Explanation

A loop in Python over a million numbers takes a few tenths of a second. `scipy.signal.lfilter` does the same recursion in compiled code.

In games with an end, one can use $\gamma = 1$. Language models are mostly trained like that: the reward comes at the [end of the answer](rl-alignment-generalized-advantage-estimation), and a long answer should not be punished for being long.

If $\gamma$ is chosen too small, the player gets short-sighted. It takes the 10 points now, even if waiting for three steps would bring 100. Many strange behaviors of trained programs come from this number and not from the learning.

## Afterwards

<details>
<summary>How are the discounted returns of all steps of a game computed in one pass?</summary>

From the end: the return of a step is its reward plus gamma times the return of the next step.

</details>

<details>
<summary>How far does a player with a discount of 0.99 look ahead?</summary>

About 1 / (1 - 0.99) = 100 steps. A reward of 1 in every step is worth 100 in total.

</details>
