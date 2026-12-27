---
name: seq-rnn-lstm-cell-forward
title: A memory with three gates (LSTM)
tags: [deep-learning, recurrent-networks]
difficulty: Intermediate
---

## Statement

A [plain recurrent cell](seq-rnn-cell-forward) writes its whole memory anew at every step, and what was there gets lost. The *LSTM*, from 1997, has a second memory, the cell state $c$, which is changed only where a gate says so. A gate is a number between 0 and 1 for each place: closed or open, or something in between.

From the input and the old memory come four rows of numbers, each $(N, H)$:

$$[a_i,\ a_f,\ a_g,\ a_o] = x W_{ih}^\top + b_{ih} + h W_{hh}^\top + b_{hh}$$

| | | |
| --- | --- | --- |
| input gate | $i = \sigma(a_i)$ | how much of the new is written |
| forget gate | $f = \sigma(a_f)$ | how much of the old is kept |
| candidate | $g = \tanh(a_g)$ | the new |
| output gate | $o = \sigma(a_o)$ | how much is shown to the outside |

$$c' = f \cdot c + i \cdot g, \qquad h' = o \cdot \tanh(c')$$

Write `lstm_cell_forward(x, h_prev, c_prev, weight_ih, weight_hh, bias_ih, bias_hh)`. It returns the pair `(h, c)`, both $(N, H)$. The weights hold all four parts below each other, in the order of the table: `weight_ih` is $(4H, D)$, `weight_hh` is $(4H, H)$, and both biases are $(4H,)$. `x` is $(N, D)$, and `h_prev` and `c_prev` are $(N, H)$.

### Example

With large biases, one can hold the gates open or closed. Closed for the new and open for the old, the memory stays as it is for a hundred steps.

```python
# The input gate is closed, the forget gate and the output gate are open.
gates = np.array([-20.0, 20.0, 0.0, 20.0])
W_ih, W_hh, zero = np.ones((4, 1)), np.zeros((4, 1)), np.zeros(4)
h, c = np.zeros((1, 1)), np.array([[0.5]])
for _ in range(100):
    h, c = lstm_cell_forward(np.array([[3.0]]), h, c, W_ih, W_hh, gates, zero)
print(h.round(3), c.round(3))
```

```text output
[[0.462]] [[0.5]]
```

### Rules

- `sigmoid` is in the starter.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one product, then cut</summary>

The four rows come from a single calculation with the shape $(N, 4H)$. `np.split(a, 4, axis=1)` cuts it into four.

</details>

<details>
<summary>Hint 2: which c?</summary>

The new hidden state looks at the *new* cell state. In which order do you have to compute the two?

</details>

## Theory

### Why it can remember

Look at $c' = f \cdot c + i \cdot g$. If $f$ is 1 and $i$ is 0, then $c' = c$, and the derivative of the new by the old is exactly 1. No weight matrix and no tanh stand in the way. A gradient passes through hundreds of such steps without shrinking. This is the same plus sign as in a [residual connection](vision-modern-residual-block), found eighteen years earlier.

The gates are learned. A cell can keep "the subject is plural" until the verb comes, and then forget it.

### Three of the numbers are questions

The gates say *how much*, so they run through a sigmoid, from 0 to 1. The candidate says *what*, and may be negative, so it runs through a tanh.

At the beginning, all gates stand at about one half, and half of the memory is lost at each step. A common trick is to start the biases of the forget gate at 1, so that the cell remembers first and learns to forget later.

## Explanation

The order input, forget, candidate, output is that of `torch.nn.LSTMCell`. Weights from other libraries may have another one, and mixing it up gives a network that runs and says nonsense.

`h` and `c` are both passed on to the next step. To the outside, for a prediction, one gives `h`.

A cell with $H$ numbers has $4 (D H + H^2 + 2H)$ weights, four times as many as a plain one. The [GRU](seq-rnn-gru-cell-forward) gets by with three parts and a single memory.

## Afterwards

<details>
<summary>What do the three gates of an LSTM decide?</summary>

How much of the new is written, how much of the old is kept, and how much of the memory is shown to the outside.

</details>

<details>
<summary>Why do gradients survive hundreds of steps in an LSTM?</summary>

With an open forget gate, the new cell state is the old one plus something. The derivative along this way is 1, and nothing is multiplied by weights.

</details>
