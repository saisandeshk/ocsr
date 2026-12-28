---
name: rl-dueling-networks
title: How good is it here, and does it matter what I do? (dueling networks)
tags: [reinforcement-learning, neural-networks, backpropagation]
difficulty: Intermediate
---

## Statement

In most moments of a drive it hardly matters whether you steer a little left or right, but it matters a lot that the road is empty. A network with one output for each action has to learn "the road is empty" for each action again, and each step teaches only the one that was taken.

A *dueling* network splits its last layer in two. One part says how good the state is, $V$, one number. The other says how much better each action is than the others, the *advantage* $A$, one number for each of $K$ actions. Together they give

$$Q_b = V + A_b - \frac{1}{K} \sum_{c} A_c$$

Everything else in [DQN](research-dqn-td-target) stays as it was.

- `dueling(V, A)` returns $Q$, $(B, K)$. `V` is $(B, 1)$ and `A` is $(B, K)$.
- `dueling_backward(g)` gets the gradient of a loss with respect to $Q$, $(B, K)$, and returns the gradients with respect to `V` and `A`, $(B, 1)$ and $(B, K)$.

### Example

One state with five actions, all of them worth 1. The learner tries one action after the other, and moves its value halfway to 1. A plain layer has five numbers, one for each action. The dueling one has $V$ and five advantages. Its step size is chosen so that the action that was tried moves halfway as well.

```python
K, plain, V, A = 5, np.zeros((1, 5)), np.zeros((1, 1)), np.zeros((1, 5))
for step in range(10):
    b = step % K
    plain[0, b] += 0.5 * (1 - plain[0, b])
    g = np.zeros((1, K))
    g[0, b] = dueling(V, A)[0, b] - 1
    gV, gA = dueling_backward(g)
    V -= 0.5 / 1.8 * gV
    A -= 0.5 / 1.8 * gA
    if step in (0, 1, 4, 9):
        print(f"{step + 1:2} steps  plain  ", plain[0].round(2))
        print("          dueling", dueling(V, A)[0].round(2))
```

```text output
 1 steps  plain   [0.5 0.  0.  0.  0. ]
          dueling [0.5  0.22 0.22 0.22 0.22]
 2 steps  plain   [0.5 0.5 0.  0.  0. ]
          dueling [0.67 0.61 0.4  0.4  0.4 ]
 5 steps  plain   [0.5 0.5 0.5 0.5 0.5]
          dueling [0.99 0.93 0.88 0.85 0.82]
10 steps  plain   [0.75 0.75 0.75 0.75 0.75]
          dueling [1.09 1.04 1.   0.97 0.94]
```

After one step, the plain layer knows something about one action. The dueling one has a guess for all five. It also has a price: the steps of the others push the first two past 1.

### Rules

- Both functions work for a batch, row by row, and change nothing that is passed in.
- `K` may be 1. Then $Q$ is $V$, and nothing flows back to `A`.

### Hints

<details>
<summary>Hint 1: which way does each number go?</summary>

`V` is added to every $Q_b$ of its row. So all of their gradients come back to it. And each $A_c$ appears in every $Q_b$, too: in one of them with a 1, and in all of them with $-1/K$.

</details>

<details>
<summary>Hint 2: the same picture twice</summary>

Forward, the mean of the row is subtracted from `A`. Write down the gradient with respect to $A_c$, and see what happens to `g` on the way back.

</details>

## Theory

### Why the mean is subtracted

With $Q_b = V + A_b$ alone, one could add 10 to $V$ and take 10 from every advantage, and nothing would change. The two parts would have no meaning of their own, and could drift away together. The mean takes this freedom away. The advantages that count add up to 0, so $V$ is the mean of the row:

$$\frac{1}{K} \sum_b Q_b = V$$

One might expect $V$ to be the value of the *best* action. For that, subtract the maximum in place of the mean. The authors tried it too, and kept the mean: it changes more slowly than the maximum, which jumps when another action takes the lead.

### What one step teaches the others

Take a step for action $a$ with the gradient $g$ and the step size $\eta$. Then $V$ moves by $-\eta g$, and $A_b$ by $-\eta g\,(\mathbb{1}[b = a] - \frac{1}{K})$. Together:

$$\Delta Q_b = -\eta g \left(1 - \tfrac{1}{K} + \mathbb{1}[b = a]\right)$$

For five actions, the one that was tried moves by $1.8\, \eta g$ and all others by $0.8\, \eta g$, so by 44 % as much. A plain layer moves the others by nothing.

## Explanation

This is no new way to learn. The goals, the loss and the store are those of DQN. Only the last layer is built in such a way that what is common to all actions has a place of its own. That is a claim about the world: that states differ more than actions do. Where it is true, one learns faster. Where every action leads somewhere else, the others are taught something wrong at first, and have to be corrected.

In a whole network, the layers below share the work already, so the plain one is not as helpless as in the example. The gain is largest with many actions of which most do the same.

## Afterwards

<details>
<summary>Which two parts does a dueling network have, and how are they put together?</summary>

The value of the state, and an advantage for each action. The value of an action is the value of the state plus its advantage, minus the mean of all advantages.

</details>

<details>
<summary>What goes wrong if the mean is not subtracted?</summary>

One can move any amount from the value to the advantages without changing the sum. The two parts then mean nothing by themselves.

</details>

<details>
<summary>When does the split help, and when not?</summary>

It helps if in many states it hardly matters what one does, above all with many actions. It does not help where the actions differ much, since a step for one of them also moves the others.

</details>
