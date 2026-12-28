---
name: research-act-output
title: Think longer about hard questions (adaptive computation time)
tags: [sequence-models, gates, efficiency]
difficulty: Advanced
---

## Statement

A network with six layers uses six layers for "2 + 2" and for a riddle. *Adaptive computation time* lets it decide by itself how long it thinks. It repeats the same step, and after each one it says two things: an answer, and how sure it is that it may stop, a number $h$ between 0 and 1. It goes on until these numbers add up to nearly 1.

Let $h_1, h_2, \dots$ be the numbers. The network stops after step $N$, the first one for which

$$h_1 + \dots + h_N \ge 1 - \epsilon$$

Every answer gets a weight. The first $N - 1$ get their own $h_n$. The last one gets what is left, the *remainder* $R = 1 - (h_1 + \dots + h_{N-1})$. So the weights add up to exactly 1, and the result is the mean of the answers with them. Thinking has a price, the *ponder cost* $N + R$, which is added to the loss during training.

Write `think(state, step, limit=100, eps=0.01)`. `step` is a function that takes a state and returns the triple `(state, answer, h)`: the next state, the answer after this step, a number or an array, and $h$. The function returns the triple of the mean answer, $N$ and the ponder cost.

If the sum has not reached the border after `limit` steps, the network stops there all the same, $N = \text{limit}$, and the last answer gets the remainder.

### Example

The step here is an old recipe for the square root of $a$: replace the guess $x$ by the mean of $x$ and $a/x$. It wants to stop when the guess no longer changes. The start is always 1.

```python
def root(state):
    a, x = state
    better = (x + a / x) / 2
    sure = np.exp(-1000 * abs(better - x) / x)
    return (a, better), better, sure

for a in (1.0, 2.0, 100.0, 1_000_000.0):
    answer, steps, cost = think((a, 1.0), root)
    print(f"{a:9} root {answer:9.4f}  steps {steps:2}  cost {cost:.2f}")
```

```text output
      1.0 root    1.0000  steps  1  cost 2.00
      2.0 root    1.4142  steps  4  cost 4.82
    100.0 root   10.0000  steps  7  cost 7.96
1000000.0 root 1000.0001  steps 14  cost 14.43
```

The nearer the start lies to the root, the sooner it stops.

### Rules

- `step` is called exactly $N$ times. The first state is `state`.
- $N$ is an `int`. It is at least 1, and `limit` is at least 1.
- With $N = 1$, the only answer has the weight 1, whatever $h_1$ is.
- Nothing that is passed in gets changed, and an answer that `step` has returned neither.

### Hints

<details>
<summary>Hint 1: what has to be known when?</summary>

After each step, you have to know whether it is the last one, since its weight depends on that. Which sum do you need for the decision, and which for the remainder?

</details>

<details>
<summary>Hint 2: only two running sums</summary>

One for the $h$ of all steps before, one for the answers times their weights. The last step adds its answer times $1 - \text{sum}$.

</details>

## Theory

### Why a mean and not the last answer

If the network returned only the last answer, then a small change of $h$ would either change nothing or, at the border, add a whole step. There would be no slope to learn from. In the mean, each $h_n$ is a weight, and a small change moves the result a little.

### What the price does

The number $N$ jumps, so it has no gradient, and one treats it as a constant. What has a slope is the remainder:

$$\frac{\partial (N + R)}{\partial h_n} = -1 \quad \text{for } n < N, \qquad 0 \quad \text{for } n = N$$

So the price pushes all $h$ before the last one up. When they have grown enough, the sum reaches the border one step sooner, and $N$ falls by 1. The price needs a small factor in front. If it is too large, the network stops at once and answers without thinking. If it is 0, nothing keeps it from going on.

### What epsilon is for

$h$ comes out of a logistic function and never reaches 1. Without $\epsilon$, the network could not stop after a single step.

## Explanation

The function keeps the sum of the $h$ *before* this step. The step is the last one if this sum plus $h$ reaches the border, and its weight is then 1 minus the sum before. A common mistake is to give the last answer its own $h_N$. The weights then add up to a bit more than 1, or to less, and all results are off by a factor that nobody sees.

In the paper, a recurrent network had to say whether the number of ones in a row is even. With the freedom to think, it learned the task, and took more steps for longer rows. The same network without it stayed close to guessing.

The idea was taken up again in transformers that repeat one layer, and in models that leave at an early layer when they are sure. The language models that think before they answer do it in another way: they write their steps down as text. The price is the same, and so is the question of [when to stop](agentic-loop-stop-step-time-budget).

## Afterwards

<details>
<summary>When does a network with adaptive computation time stop?</summary>

When its halting numbers add up to at least $1 - \epsilon$, or at a fixed limit.

</details>

<details>
<summary>Which weight does the last answer get, and why not its own halting number?</summary>

The remainder, 1 minus the sum of all earlier numbers. So the weights add up to exactly 1.

</details>

<details>
<summary>The number of steps has no gradient. How can the network learn to think less?</summary>

The remainder has one. The price raises the halting numbers of the earlier steps, until the sum reaches the border one step sooner.

</details>
