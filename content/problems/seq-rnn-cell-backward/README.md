---
name: seq-rnn-cell-backward
title: Which step was to blame? (backpropagation through time)
tags: [recurrent-networks, backpropagation]
difficulty: Advanced
---

## Statement

A [recurrent cell](seq-rnn-cell-forward) uses the same weights at every step. When the answer at step 10 is wrong, the reason may lie at step 8, where something was not remembered. So the error has to travel back from memory to memory, and at each step it leaves a part of the gradient behind, all for the same weights.

One step computes $h' = \tanh(z)$ with $z = x W_{ih}^\top + b_{ih} + h W_{hh}^\top + b_{hh}$. If $G'$ is the gradient of the loss with respect to the new memory $h'$, then

$$G_z = G' \odot (1 - h'^2), \qquad G_x = G_z W_{ih}, \qquad G_h = G_z W_{hh}$$

and the weights get $G_z^\top x$ and $G_z^\top h$. Each bias gets the sum of $G_z$ over the batch.

**One step.** `rnn_cell_backward(grad_h, h_next, x, h_prev, weight_ih, weight_hh)` returns the six gradients `(grad_x, grad_h_prev, grad_weight_ih, grad_weight_hh, grad_bias_ih, grad_bias_hh)`, each in the shape of what it belongs to.

**All steps.** `rnn_backward(xs, hs, grads, weight_ih, weight_hh)` returns `(grad_weight_ih, grad_weight_hh, grad_bias)`, summed over the whole sequence. `grad_bias` is the gradient of one of the two biases.

| | shape | |
| --- | --- | --- |
| `x`, `h_prev`, `h_next`, `grad_h` | $(N, D)$, then $(N, H)$ | one step: `grad_h` is $G'$, `h_next` is $h'$ |
| `weight_ih`, `weight_hh` | $(H, D)$, $(H, H)$ | the biases have $(H,)$ |
| `xs` | $(T, N, D)$ | the inputs |
| `hs` | $(T + 1, N, H)$ | the memories: `hs[0]` is the start, `hs[t + 1]` comes after step $t$ |
| `grads` | $(T, N, H)$ | `grads[t]` is what the output at step $t$ says about `hs[t + 1]` |

The memory after step $t$ acts on the loss in two ways: through the output at this step, and through everything that comes later.

### Example

A network reads a row of $+1$ and $-1$, and is to say at each step what came *two steps ago*. A guess of 0 has the loss 1. Your gradients teach it to remember.

```python
rng = np.random.default_rng(0)
W_ih, b, c = 0.3 * rng.normal(size=(16, 1)), np.zeros(16), np.zeros(16)
W_hh = 0.5 * np.linalg.qr(rng.normal(size=(16, 16)))[0]
for i in range(101):
    xs, hs = rng.choice([-1.0, 1.0], size=(20, 32, 1)), [np.zeros((32, 16))]
    for x in xs:
        hs.append(np.tanh(x @ W_ih.T + b + hs[-1] @ W_hh.T))
    hs = np.array(hs)
    error = hs[3:] @ c - xs[:-2, :, 0]
    if i % 20 == 0:
        print(i, np.mean(error**2).round(4))
    slope, grads = 2 * error / error.size, np.zeros((20, 32, 16))
    grads[2:] = slope[:, :, None] * c
    g_ih, g_hh, g_b = rnn_backward(xs, hs, grads, W_ih, W_hh)
    c = c - 0.3 * np.einsum("tn,tnh->h", slope, hs[3:])
    W_ih, W_hh, b = W_ih - 0.3 * g_ih, W_hh - 0.3 * g_hh, b - 0.3 * g_b
```

```text output
0 1.0
20 0.0023
40 0.0013
60 0.0008
80 0.0006
100 0.0005
```

### Rules

- The gradients of the weights are sums over the batch and over the steps, not means.
- A sequence has at least one step.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the slope of tanh</summary>

Its derivative is $1 - \tanh^2(z)$, and $\tanh(z)$ is there already. So $z$ itself is not needed.

</details>

<details>
<summary>Hint 2: which way round?</summary>

`weight_hh` is square, so its transpose fits as well, and gives something else. In the forward direction there is a $W^\top$. What stands there on the way back?

</details>

<details>
<summary>Hint 3: two gradients meet</summary>

Go from the last step to the first and carry the gradient from later steps along. It is 0 at the end. What has to be added to it before the cell of step $t$ gets it?

</details>

## Theory

### The network, rolled out

Think of the ten steps as ten layers that happen to share their weights. For layers of their own, each would get its gradient as usual. With shared weights, a small change of $W$ changes all ten at once, and the effects add up:

$$\frac{\partial L}{\partial W} = \sum_t \left. \frac{\partial L}{\partial W} \right|_{\text{as used at step } t}$$

So there is nothing new in this algorithm, only a sum. Its name is *backpropagation through time*.

### What is lost without the way back in time

Leave out the gradient that comes from later steps, so that each step learns only from its own output. Then nothing tells step 3 that its memory is needed at step 5. Take the experiment of the example with a distance of three steps. After 1,000 rounds, the loss is below 0.001 with this gradient, and still above 0.9 without it. The memory exists, but nobody teaches it what to keep.

## Explanation

`rnn_backward` is a loop over `rnn_cell_backward`. The gradients of the weights are added up, and `grad_h_prev` is handed on. Two mistakes are common. One adds `grads[t]` after the cell instead of before, so that the output of a step does not teach this very step. Or one overwrites the sum of the weights with the last step.

All memories have to be kept for the way back, so the space grows with the number of steps. For long texts one [cuts the way back into pieces](research-zaremba-bptt-chunks).

At each step the gradient is multiplied by $W_{hh}$ and by a slope below 1. [What that does over many steps](seq-rnn-bptt-vanishing-exploding) is the great trouble of these networks.

The two biases always get the same gradient, since they are added to the same sum. PyTorch keeps both for a library of its graphics cards.

## Afterwards

<details>
<summary>Why does the gradient of a recurrent weight have a part for every step?</summary>

The same weight is used at every step. A change of it acts at all of them, and the effects add up.

</details>

<details>
<summary>From which two sides does a memory in the middle of a sequence get its gradient?</summary>

From the output at its own step, and from the next memory, which carries everything that comes later.

</details>

<details>
<summary>What can a recurrent network not learn if the gradient is not passed back through time?</summary>

To keep something that is needed only some steps later. Nothing tells the earlier step that its memory mattered.

</details>
