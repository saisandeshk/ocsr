---
name: research-lookahead-trajectory
title: Five steps forward, half of the way back (Lookahead)
tags: [optimization, training]
difficulty: Intermediate
---

## Statement

In a narrow valley, an optimizer jumps from one wall to the other. A smaller learning rate would calm it down, and also slow it down along the valley. *Lookahead* leaves the optimizer as it is and puts a second set of weights beside it. The *fast* weights run ahead for $k$ steps. Then the *slow* weights go a part $\alpha$ of the way to where the fast ones have arrived, and the fast ones start again from there:

$$\phi \leftarrow \phi + \alpha\, (\theta_k - \phi), \qquad \theta \leftarrow \phi$$

The jumps to the left and to the right cancel, and what they have in common stays.

Write `lookahead(w, step, k, alpha, rounds)`. `step` is a function that takes the weights $(D,)$ and returns them after one step of any optimizer. `w`, $(D,)$, is where both sets start. A round is `k` calls of `step` and one move of the slow weights. Return the slow weights after each round, as an array of the shape $(\text{rounds}, D)$.

### Example

A valley that is a hundred times steeper across than along: the loss is $\frac12 (x^2 + 100\, y^2)$. The learning rate is a little too large. Plain descent makes the same 30 steps.

```python
steep = np.array([1.0, 100.0])

def step(w):
    return w - 0.0205 * steep * w

w = np.array([10.0, 1.0])
print(lookahead(w, step, k=5, alpha=0.5, rounds=6).round(4))
for _ in range(30):
    w = step(w)
print("plain:", w.round(4))
```

```text output
[[ 9.5081e+00 -1.3810e-01]
 [ 9.0404e+00  1.9100e-02]
 [ 8.5957e+00 -2.6000e-03]
 [ 8.1728e+00  4.0000e-04]
 [ 7.7708e+00 -1.0000e-04]
 [ 7.3885e+00  0.0000e+00]]
plain: [5.372  4.3219]
```

Across the valley, plain descent has left its place, and Lookahead has come to rest. Along the valley, Lookahead is slower.

### Rules

- `step` is called exactly `k * rounds` times, each time with the fast weights.
- $\alpha$ lies between 0 and 1. With $\alpha = 1$ nothing is left but the optimizer itself.
- With 0 rounds, the result has the shape $(0, D)$.
- `w` stays as it is.

### Hints

<details>
<summary>Hint 1: two loops</summary>

The outer loop counts the rounds, the inner one the steps of the fast weights. What do the fast weights begin with in each round?

</details>

<details>
<summary>Hint 2: an empty result</summary>

`np.array([])` has the shape `(0,)`. If you set up the array of results before the loop, its shape is right in every case.

</details>

## Theory

### What a round does across the valley

For the loss $\frac{a}{2} y^2$ and the learning rate $\eta$, one step multiplies $y$ by $c = 1 - \eta a$. A round multiplies the slow weight by

$$1 - \alpha + \alpha\, c^k$$

In the example, $c = 1 - 2.05 = -1.05$ across the valley, and $c^5 = -1.28$. Plain descent grows by this factor in every five steps. The slow weight is multiplied by $0.5 - 0.64 = -0.14$, and shrinks. The two halves cancel because $c^k$ is negative. With an even $k$, the fast weight comes back to the side where it began, and this effect is lost.

### The noise gets smaller

In a real training, the gradient of each batch is off by chance, and the weights tremble around the minimum. For the loss above with noise in the gradient, the paper computes how much of this trembling is left. The variance of the slow weights, divided by that of the optimizer alone, is

$$\frac{\alpha^2 (1 - c^{2k})}{\alpha^2 (1 - c^{2k}) + 2 \alpha (1 - \alpha)(1 - c^k)}$$

This is always below 1 for $c$ between 0 and 1. With $\alpha = 0.5$, $k = 5$ and $c = 0.5$, it is 0.34. A third of the variance is left, without a smaller learning rate. One of the tests measures this number.

## Explanation

Only the fast weights ever see a gradient. The slow ones cost a second copy of the weights and one addition every $k$ steps, and nothing else.

`step` stands for any optimizer. With [Adam](dl-training-adam-full-update) inside, one has to decide what happens to its averages after a round. The paper names three ways: keep them, average them as well, or start them anew.

What the network is judged by are the slow weights. If one measures the validation loss in the middle of a round, one sees the fast weights, and a loss that jumps in the rhythm of $k$.

An average of all weights of a run, as an exponential mean, calms the noise too. But this mean only watches. In Lookahead, the optimizer goes on from the average, so the path itself changes.

## Afterwards

<details>
<summary>What are the slow and the fast weights of Lookahead?</summary>

The fast ones are trained by an ordinary optimizer for $k$ steps. Then the slow ones move a part $\alpha$ of the way towards them, and the fast ones start again from the slow ones.

</details>

<details>
<summary>Why does it help in a narrow valley?</summary>

The jumps from wall to wall point in opposite directions and cancel in the average. The movement along the valley has the same direction in every step and stays.

</details>

<details>
<summary>What does Lookahead cost?</summary>

One more copy of the weights, one addition every $k$ steps, and some speed where the optimizer alone would have gone straight ahead.

</details>
