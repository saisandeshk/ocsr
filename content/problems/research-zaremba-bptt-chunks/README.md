---
name: research-zaremba-bptt-chunks
title: Cut the way back, but keep the memory (truncated backpropagation)
tags: [recurrent-networks, training, backpropagation]
difficulty: Advanced
---

## Statement

A book has 100,000 words, one after the other. To learn from it as a single sequence, a recurrent network would have to keep 100,000 memories for the way back, and would make one step of training for the whole book. So one cuts the sequence into pieces of, say, 35 words. The gradient ends at the border of each piece. The memory does not: the next piece begins with the memory that the last one ended with.

The network has a memory $h$ with $H$ numbers and says one number $y = h \cdot c$ at each step. Write `train_in_chunks(xs, targets, weights, length, lr, carry=True)`, one pass through a long sequence:

1. Take the next piece of `length` steps. The last piece may be shorter.
2. Go through it with the present weights. The memory starts at 0 in the first piece. Later it starts with the last memory of the piece before, or at 0 again if `carry` is `False`.
3. The loss of the piece is the mean of $(y - \text{target})^2$ over its steps and the batch. Compute the gradients within the piece, and make one step $w \leftarrow w - \text{lr} \cdot \text{gradient}$ for all four weights.

It returns the pair of the new weights and an array with the loss of each piece.

| | shape | |
| --- | --- | --- |
| `xs`, `targets` | $(T, N, D)$, $(T, N)$ | $N$ sequences side by side |
| `weights` | | the tuple `(weight_ih, weight_hh, bias, c)`, with the shapes $(H, D)$, $(H, H)$, $(H,)$, $(H,)$ |

The starter brings `rnn_cell_forward` and [`rnn_backward`](seq-rnn-cell-backward) along. The cell has two biases. Give `bias` for the first, and 0 for the second.

### Example

The network is to say what came six steps ago in a row of $+1$ and $-1$. A guess of 0 has the loss 1. What is left at the end of a long sequence, for different pieces?

```python
rng = np.random.default_rng(0)
W_ih = 0.3 * rng.normal(size=(16, 1))
W_hh = 0.5 * np.linalg.qr(rng.normal(size=(16, 16)))[0]
start = W_ih, W_hh, np.zeros(16), np.zeros(16)
xs = rng.choice([-1.0, 1.0], size=(20_000, 32, 1))
targets = np.concatenate([np.zeros((6, 32)), xs[:-6, :, 0]])
for length, carry in ((1, True), (5, True), (10, True), (10, False)):
    _, losses = train_in_chunks(xs, targets, start, length, 0.1, carry)
    print(f"pieces of {length:2}, memory carried: {carry!s:5}", end="  ")
    print(f"updates: {len(losses):5}, loss: {losses[-20:].mean():.3f}")
```

```text output
pieces of  1, memory carried: True   updates: 20000, loss: 1.017
pieces of  5, memory carried: True   updates:  4000, loss: 0.981
pieces of 10, memory carried: True   updates:  2000, loss: 0.001
pieces of 10, memory carried: False  updates:  2000, loss: 0.607
```

### Rules

- The memory that is handed on was computed with the weights from before the update.
- `length` may be larger than $T$. Then there is a single piece.
- `weights` and its arrays are not changed: return new ones.

### Hints

<details>
<summary>Hint 1: three nested things</summary>

`for start in range(0, T, length)` goes from piece to piece. Inside, a loop collects the memories: first the start, then one after each step. `rnn_backward` wants all of them as one array.

</details>

<details>
<summary>Hint 2: from the loss to the memories</summary>

Let $e$ be the error of each step and sentence, and $s = 2e / (\text{number of errors})$. What is the gradient of the loss with respect to one memory, if $y = h \cdot c$? And with respect to $c$, which is used at every step?

</details>

## Theory

### What can be learned with short pieces

In a piece of $k$ steps, the gradient reaches back at most $k - 1$ steps. With pieces of five steps, no error ever gets to an input that came six steps earlier. So nothing tells the network to keep it.

With pieces of ten, the error cannot get there either in the first six steps of a piece. In the other four it can. The weights are the same everywhere, so what these four steps teach holds for all. The distance has to fit into the piece, and not every case of it.

Short distances are sometimes learned without any gradient through time. A memory with random weights keeps a weak echo of the last few inputs, and the last layer learns to read it. With a distance of three, even pieces of a single step get along here. With six, the echo is too weak.

### Why the memory has to be handed on

If the memory starts at 0 in each piece, then the first six answers of each piece cannot be known. Of ten answers six are guesses, and the loss cannot get below $6/10$.

The network has to use at the end what it has practiced: a memory that is never empty.

## Explanation

In PyTorch, the cut is a single word: `h = h.detach()`. If it is missing, the second piece tries to go back through the first one, whose values are gone, and there is an error. If the whole line is missing, and a new memory of zeros is made for each piece, there is no error, and the network is worse.

The order of the pieces matters now. They must not be shuffled, and row $n$ of a piece has to go on where row $n$ of the last one ended. For a text one cuts the whole stream into $N$ long rows and reads them side by side. The paper had 20 rows and pieces of 35 words.

The memory comes from weights that have changed since, by one step of training. So it is slightly out of date. Nobody minds, because the steps are small.

[Transformers](txf-llmeng-sequence-packing) have no memory to hand on. Each piece stands alone, and the length of the piece is all that the model ever sees. Transformer-XL brought the handing on back, for the keys and values of the last piece.

## Afterwards

<details>
<summary>What is cut in truncated backpropagation through time, and what is not?</summary>

The way of the gradient ends at the border of each piece. The memory is handed over to the next piece.

</details>

<details>
<summary>What does `h.detach()` do between two pieces?</summary>

It keeps the numbers of the memory and forgets how they came about. So the gradient of the next piece stops there.

</details>

<details>
<summary>Why must the pieces not be shuffled if the memory is handed on?</summary>

Each piece has to begin where the one before ended. Otherwise the memory belongs to another place of the text.

</details>
