---
name: seq-rnn-bidirectional
title: Read it from both ends, and mind the filler (bidirectional RNN)
tags: [recurrent-networks, text, padding]
difficulty: Intermediate
---

## Statement

"They sat down by the bank ..." What kind of bank? The words that decide it come later. A [recurrent network](seq-rnn-cell-forward) has not read them yet when it comes to "bank". A *bidirectional* network reads the sentence twice: once from left to right, and once from right to left, with other weights. Then it puts both memories of each word side by side. So every word knows what came before and what comes after.

There is a trap in batches. Shorter sentences are filled up at the end with zeros to the length of the longest. The network that comes from the right meets this filler *first*. If it reads it, the last word of a short sentence gets a memory of nothing but filler.

Write `bidirectional_rnn(xs, lengths, forward, backward)`.

| | shape | |
| --- | --- | --- |
| `xs` | $(T, N, D)$ | $N$ sentences, the steps first |
| `lengths` | $(N,)$ | how many steps of each sentence are real, from 1 to $T$ |
| `forward`, `backward` | | for each direction a tuple `(weight_ih, weight_hh, bias_ih, bias_hh)`, with $H$ numbers of memory |
| result | $(T, N, 2H)$ | for each step the memory from the left, then the one from the right |

Both memories start at 0: the one from the left before the first word, the one from the right behind the last *real* word of each sentence. `rnn_cell_forward` is there for one step.

### Example

Two sentences with a single number of memory for each direction. The second has only two real steps. Its values are the same as in the row below, where it stands alone, without filler.

```python
weights = np.array([[1.0]]), np.array([[0.5]]), np.array([0.1]), np.zeros(1)
xs = np.array([[1.0, 2.0], [0.0, -1.0], [0.0, 0.0], [1.0, 0.0]])[:, :, None]
both = bidirectional_rnn(xs, np.array([4, 2]), weights, weights)
print(both[:, 0].round(2).T)
print(both[:, 1].round(2).T)
alone = bidirectional_rnn(xs[:2, 1:], np.array([2]), weights, weights)
print(alone[:, 0].round(2).T)
```

```text output
[[0.8  0.46 0.32 0.85]
 [0.85 0.32 0.46 0.8 ]]
[[ 0.97 -0.39  0.    0.  ]
 [ 0.94 -0.72  0.    0.  ]]
[[ 0.97 -0.39]
 [ 0.94 -0.72]]
```

### Rules

- At the steps behind the end of a sentence, all $2H$ numbers are 0.
- The result has the order of the sentence in both halves: `result[t]` belongs to step $t$, also for the memory from the right.
- The two directions may have different weights and the same $H$.
- One loop over the steps for each direction is fine, a loop over the sentences is not. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: where the second network begins</summary>

It starts at step $T - 1$ for the whole batch. For which sentences is this step real? What should the memory of the others be after this step?

</details>

<details>
<summary>Hint 2: a memory that stays at 0</summary>

`t < lengths` says for each sentence whether step $t$ is real. Where it is not, set the new memory to 0. Then the last real word finds what it should find: a start from 0.

</details>

<details>
<summary>Hint 3: one function for both</summary>

The two directions differ only in the order of the steps and in the weights. Write the result of each step to its place $t$. Then nothing has to be turned around at the end.

</details>

## Theory

### What each half knows

After step $t$, the memory from the left has seen the steps $0$ to $t$, and the one from the right the steps from the last down to $t$. Both have seen step $t$ itself. Side by side, they have seen everything, and the sentence is cut exactly at this word.

The first half of the *last* word has seen the whole sentence, and so has the second half of the *first* word. If one needs a single vector for the sentence, one takes these two. The last row of the result would be wrong for it: there, the memory from the right has seen a single word.

### Where it cannot be used

A network that writes the next word must not look to the right, for there stands the answer. The same holds for everything that happens live, such as speech while it is spoken. Reading is for both directions, writing for one.

## Explanation

The mask does two things at once. It sets the results in the filler to 0, and it holds the memory at 0 until the first real word. In the direction from the left, the memory behind the end is of no use to anybody, so the same line does no harm there.

If the mask is missing, the results are still plausible numbers. With zeros as filler and without a bias, the memory even stays at 0 by chance, and everything seems right. With a bias, it moves, and a sentence gets another meaning by standing next to a longer one. The test for it is in the example: a sentence alone, and the same sentence in a batch.

In PyTorch, `nn.RNN(..., bidirectional=True)` makes this very mistake if it gets a filled-up batch. `pack_padded_sequence` tells it the lengths.

BERT brought the same idea to transformers. [Its attention](lm-padding-attention-mask) looks to both sides in every layer, and not only at the end, and the filler has to be hidden there as well.

## Afterwards

<details>
<summary>What does a bidirectional network know about a word that an ordinary one does not?</summary>

What comes after it. A second network reads from the right, and both memories are put side by side.

</details>

<details>
<summary>What goes wrong with filled-up sentences in the direction from the right?</summary>

The network reads the filler first. The memory of the last real word then depends on how long the longest sentence of the batch is.

</details>

<details>
<summary>Why can a model that writes texts not be bidirectional?</summary>

At the time of writing, the words to the right do not exist. During training they do, and the model would read the answer.

</details>
