---
name: seq-rnn-gru-cell-forward
title: One gate for keep and write (GRU)
tags: [deep-learning, recurrent-networks]
difficulty: Intermediate
---

## Statement

An [LSTM](seq-rnn-lstm-cell-forward) decides separately how much of the old to keep and how much of the new to write. The *GRU*, from 2014, uses one gate for both: what is not kept is replaced. It also does without the second memory. That is a quarter fewer weights, and for many tasks it is as good.

It has three parts, each $(N, H)$. The parts from the input and those from the memory are needed separately:

$$[a_r, a_z, a_n] = x W_{ih}^\top + b_{ih}, \qquad [m_r, m_z, m_n] = h W_{hh}^\top + b_{hh}$$

| | |
| --- | --- |
| reset gate | $r = \sigma(a_r + m_r)$: how much of the old goes into the new |
| update gate | $z = \sigma(a_z + m_z)$: how much of the old is kept |
| the new | $n = \tanh(a_n + r \cdot m_n)$ |

$$h' = z \cdot h + (1 - z) \cdot n$$

Write `gru_cell_forward(x, h_prev, weight_ih, weight_hh, bias_ih, bias_hh)`, which returns $h'$, $(N, H)$. The weights hold the three parts below each other, in the order of the table: `weight_ih` is $(3H, D)$, `weight_hh` is $(3H, H)$, both biases are $(3H,)$. `x` is $(N, D)$ and `h_prev` is $(N, H)$.

### Example

A large bias holds the update gate open or closed. Open, the memory stays. Closed, it is replaced.

```python
W_ih, W_hh, zero = np.ones((3, 1)), np.ones((3, 1)), np.zeros(3)
x, h = np.array([[1.0]]), np.array([[-0.5]])
for update in (20.0, -20.0):
    bias = np.array([0.0, update, 0.0])
    print(gru_cell_forward(x, h, W_ih, W_hh, bias, zero).round(3))
```

```text output
[[-0.5]]
[[0.597]]
```

### Rules

- `sigmoid` is in the starter.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: why the parts are needed separately</summary>

The reset gate multiplies only the part that comes from the memory, $m_n$. If you add both products first, as in the LSTM, you cannot get at it any more.

</details>

<details>
<summary>Hint 2: cutting</summary>

`np.split(a, 3, axis=1)` cuts a table into three. You need it twice.

</details>

## Theory

### A mixture instead of a sum

$h' = z \cdot h + (1 - z) \cdot n$ is a weighted mean of the old and the new. With $z$ near 1, the memory passes through unchanged, and so does the gradient. This solves the same problem as the cell state of the LSTM. And since a mean of two numbers between $-1$ and 1 stays between them, no tanh is needed at the end.

### What the reset gate is for

With $r = 0$, the new is computed as if there were no memory: the cell starts afresh, for instance at the beginning of a new sentence. It can do this for some of its numbers and not for others.

## Explanation

Here the reset gate is applied *after* the product with $W_{hh}$. The original paper applies it before, to $h$ itself: $W (r \cdot h)$. The two are not the same, and weights from one do not work in the other. PyTorch uses the form of this page, because it can be computed with one product, and Keras has a switch for it, `reset_after`.

In the paper, the roles of $z$ and $1 - z$ are swapped as well. When you read about a GRU, look at the last formula first.

GRU or LSTM? Nobody can say it in advance. The GRU is smaller and learns a little faster. The LSTM can count, since its cell state may grow without limit, and the GRU cannot.

## Afterwards

<details>
<summary>What does a GRU do with a single gate for which the LSTM has two?</summary>

It keeps the share z of the old and writes 1 - z of the new. What is not kept is replaced.

</details>

<details>
<summary>What do you check before you load GRU weights from another library?</summary>

Whether the reset gate is applied before or after the product with the weights, which of the two shares the update gate stands for, and the order of the parts.

</details>
