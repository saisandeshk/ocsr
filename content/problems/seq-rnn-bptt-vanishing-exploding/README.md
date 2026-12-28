---
name: seq-rnn-bptt-vanishing-exploding
title: How far back can it learn?
tags: [recurrent-networks, gradients]
difficulty: Intermediate
---

## Statement

"The keys that my uncle had left on the table yesterday *were* gone." To write "were", a network has to remember "keys" over nine words. A [recurrent network](seq-rnn-cell-forward) carries a state from word to word, so it could. But can it *learn* to? For that, the error at "were" has to reach back to "keys", through nine steps. Each step multiplies it by the same matrix and a factor below 1. After enough steps, it is gone, or it has become enormous.

The network computes $h_t = \tanh(W h_{t-1} + \text{input}_t)$ with $n$ numbers in its state. If $g$ is the gradient of the loss with respect to $h_t$, one step further back it is

$$g_{t-1} = W^\top \big( (1 - h_t^2) \odot g_t \big)$$

- `reach(W, states, grad)` gets all states, $(T, n)$ with row $t$ for $h_t$, and the gradient at the last one, $(n,)$. Return the length (the Euclidean norm) of the gradient at each state, $(T,)$, where entry $k$ belongs to the state $k$ steps before the last. Entry 0 is the length of `grad` itself.
- `memory(lengths, share=0.01)` returns the first number of steps after which less than this share of the length at the start is left, or `None` if that never happens.
- `clipped(grad, limit)` is the usual help against gradients that are too long. If the length is above `limit`, return the gradient shortened to this length, in the same direction. Otherwise, return it as it is.

### Example

Three networks that differ only in the size of their matrix. The length of the gradient at the end, and 10, 50 and 99 words back.

```python
rng = np.random.default_rng(0)
turn = np.linalg.qr(rng.normal(size=(16, 16)))[0]
states, grad = np.tanh(0.2 * rng.normal(size=(100, 16))), rng.normal(size=16)
for size in (0.8, 1.0, 1.2):
    lengths = reach(size * turn, states, grad)
    after = "".join(f"{lengths[k]:10.2g}" for k in (0, 10, 50, 99))
    print(f"{size}: {after}   memory: {memory(lengths)}")
```

```text output
0.8:          3       0.2   4.9e-06   1.6e-11   memory: 17
1.0:          3       1.9      0.34     0.063   memory: None
1.2:          3        12   3.1e+03   4.4e+06   memory: None
```

### Rules

- `states` has at least one row.
- A gradient of length 0 stays 0 everywhere, and its `memory` is `None`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which state belongs to which step</summary>

To get from $h_t$ to $h_{t-1}$, you need the factor $1 - h_t^2$ of the *later* state. With 5 states there are 4 steps. Which row is never needed?

</details>

<details>
<summary>Hint 2: a vector and never a matrix</summary>

Carry the gradient along as a vector. Multiplying all the matrices with each other first would take $n$ times as much work.

</details>

## Theory

### A product of a hundred matrices

After $k$ steps, the gradient was multiplied $k$ times by $W^\top$ and by the factors. If $W$ makes vectors shorter by 0.8 on average, $0.8^{50}$ is left of the start after 50 steps: one hundred-thousandth. If it makes them longer by 1.2, it is $1.2^{50} \approx 9100$ times as much. Only a factor of nearly exactly 1 gets through, and the training would have to keep it there.

The tanh works against it too. Its slope is 1 only for a state of 0. A state of 0.9 lets 19 % pass. So a network whose states are far from 0, because they have something to say, forgets the fastest.

### The two troubles are not alike

A gradient that explodes is soon noticed: the loss jumps, or becomes `nan`. Shortening it helps. A gradient that vanishes shows nothing. The network learns well from the last ten words, and the loss falls. That it learns nothing from the words before them has to be found out by looking, for example with this function.

## Explanation

Clipping keeps the direction and changes only the length. Cutting off every number by itself would turn the vector.

An [LSTM](seq-rnn-lstm-cell-forward) does not multiply its memory by a matrix, but by a gate between 0 and 1, which can stay close to 1. So the factor for each step is under the control of the network. That made texts of some hundred words possible. Attention ended the question: there, the way from any word to any other is a single step.

In 2023, recurrent networks came back, without the tanh and with a matrix whose factors are chosen with care. [State space models](research-mamba-zoh-discretize) are such networks.

## Afterwards

<details>
<summary>Why do recurrent networks learn little from words that are far back?</summary>

On its way back, the gradient is multiplied by the same matrix and by slopes below 1 in every step. After many steps, almost nothing is left.

</details>

<details>
<summary>What does clipping do to a gradient, and against which trouble does it help?</summary>

It shortens a gradient that is too long and keeps its direction. It helps against gradients that explode, not against those that vanish.

</details>
