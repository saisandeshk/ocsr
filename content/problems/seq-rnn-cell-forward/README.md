---
name: seq-rnn-cell-forward
title: A network with a memory
tags: [deep-learning, recurrent-networks]
difficulty: Beginner
---

## Statement

To understand the end of a sentence, one has to remember its beginning. A *recurrent* network reads one step after the other and carries a list of numbers along, its *hidden state*: what it remembers so far. At each step it mixes what comes in with what it remembers, and the result is the new memory.

$$h' = \tanh\left(x W_{ih}^\top + b_{ih} + h W_{hh}^\top + b_{hh}\right)$$

Write `rnn_cell_forward(x, h_prev, weight_ih, weight_hh, bias_ih, bias_hh)`, one step for a batch of $N$ sequences.

| | shape | |
| --- | --- | --- |
| `x` | $(N, D)$ | what comes in at this step |
| `h_prev` | $(N, H)$ | the memory so far |
| `weight_ih`, `bias_ih` | $(H, D)$, $(H,)$ | from the input to the memory |
| `weight_hh`, `bias_hh` | $(H, H)$, $(H,)$ | from the old memory to the new one |
| result | $(N, H)$ | the new memory |

### Example

One number of memory that forgets a tenth at each step. What came in at the first step can still be seen at the fourth.

```python
W_ih, W_hh, zero = np.array([[1.0]]), np.array([[0.9]]), np.zeros(1)
h = np.zeros((1, 1))
for x in (0.5, 0.0, 0.0, 0.0):
    h = rnn_cell_forward(np.array([[x]]), h, W_ih, W_hh, zero, zero)
    print(h.round(3), end=" ")
```

```text output
[[0.462]] [[0.393]] [[0.34]] [[0.297]]
```

### Rules

- The $N$ sequences of the batch know nothing of each other.
- Nothing that is passed in gets changed: the old memory is still needed for the way back.

### Hints

<details>
<summary>Hint 1: two linear layers</summary>

The bracket is the sum of two linear layers, one for the input and one for the memory. Both give $(N, H)$.

</details>

<details>
<summary>Hint 2: which way round?</summary>

`weight_hh` is square, so `h_prev @ weight_hh` runs without an error too. What does the formula say?

</details>

## Theory

### The same weights at every step

The cell is used again for each step, with the same weights. So the network has the same size for ten steps and for a thousand, and what it has learned about a word at the beginning holds at the end as well. A convolution does the same along a line, and sees only a few neighbors. The memory reaches back to the start, in principle.

### Why it forgets all the same

On the way back through the steps, the gradient is multiplied at each one by $W_{hh}$ and by the slope of the tanh, which is at most 1. If this product is a little below 1, hardly anything is left after fifty steps: $0.9^{50} = 0.005$. The network cannot learn that a word at the beginning mattered. If it is above 1, the gradient grows beyond all bounds. The [LSTM](seq-rnn-lstm-cell-forward) was invented for this.

## Explanation

The tanh keeps the memory between $-1$ and 1, however long the sequence is. Without it, the numbers would grow or shrink at each step without any limit.

The two biases do the same thing twice, since they are added up. PyTorch has both because one library for GPUs wants them, and `torch.nn.RNNCell` keeps them for that reason.

A turned square matrix is the mistake that no error shows. The test for it uses weights that are not symmetric. Your own tests should do so too.

Transformers have replaced recurrent networks for texts, because they read all steps at once and not one after the other. For signals that come in live, one value at a time, a cell with a memory is still a good and small solution.

## Afterwards

<details>
<summary>What does a recurrent cell get at each step, and what does it return?</summary>

The input of this step and the memory so far. It returns the new memory.

</details>

<details>
<summary>Why can a plain recurrent network hardly learn that something 50 steps ago mattered?</summary>

The gradient is multiplied by the same weights and a slope below 1 at every step, and after 50 steps almost nothing is left of it.

</details>
