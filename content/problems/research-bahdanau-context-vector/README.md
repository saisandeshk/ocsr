---
name: research-bahdanau-context-vector
title: "The context vector, and the way back"
tags: [attention, translation, backpropagation]
difficulty: Intermediate
---

## Statement

The weights are known, and what is left of attention is a mean: the context vector is the sum of the source vectors, each times its weight. The more interesting half is the way back. When the network learns, every source word receives a part of the gradient, and the weight says how large it is. A word at the start of a long sentence gets it directly, without a walk through all the words in between. That is why attention made long sentences learnable.

**Forward.** `context_vector(weights, H)` returns, for one sentence or for a batch,

$$c = \sum_j \alpha_j h_j$$

**Backward.** `context_backward(grad_c, weights, H)` gets the gradient of the loss with respect to `c` and returns the gradients with respect to both inputs, `(grad_weights, grad_H)`.

| array | one sentence | a batch |
|---|---|---|
| `weights`, `grad_weights` | `(J,)` | `(B, J)` |
| `H`, `grad_H` | `(J, d)` | `(B, J, d)` |
| `c`, `grad_c` | `(d,)` | `(B, d)` |

### Example

Three words, and most of the attention is on the last. In the gradient for `H`, each row is the same vector `[1, 10]` times the weight of its word.

```python
weights = np.array([0.0, 0.25, 0.75])
H = np.array([[9.0, 9.0], [4.0, 0.0], [0.0, 8.0]])
print(context_vector(weights, H))
grad_weights, grad_H = context_backward(np.array([1.0, 10.0]), weights, H)
print(grad_weights)
print(grad_H)
```

```text output
[1. 6.]
[99.  4. 80.]
[[0.   0.  ]
 [0.25 2.5 ]
 [0.75 7.5 ]]
```

### Rules

- Both functions serve one sentence and a batch, and the sentences of a batch do not mix.
- The gradients have the shapes of what they belong to.
- No loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: when a batch goes wrong</summary>

For one sentence, `weights @ H` is right. For a batch it multiplies `(B, J)` with `(B, J, d)`. What does `@` do with these shapes? Write down what you want instead, letter by letter: which axes are in the result, and which one is summed?

</details>

<details>
<summary>Hint 2: one number at a time</summary>

For a single sentence, $c_k = \sum_j \alpha_j H_{jk}$. By how much does $c_k$ change with $\alpha_j$? By how much with $H_{jk}$? Now multiply with the gradient of $c_k$ and sum over everything that is affected.

</details>

<details>
<summary>Hint 3: letters for the way back</summary>

`np.einsum` with `...` for the axes that may or may not be there: the forward sum is `"...j,...jk->...k"`. Exchange what is given and what you look for, and you have the other two.

</details>

## Theory

### The two gradients

In $c_k = \sum_j \alpha_j H_{jk}$, the weight $\alpha_j$ appears in all $d$ numbers of $c$, and $H_{jk}$ only in $c_k$. With $g_k = \partial L / \partial c_k$ the chain rule gives

$$\frac{\partial L}{\partial \alpha_j} = \sum_k g_k H_{jk} \qquad \frac{\partial L}{\partial H_{jk}} = \alpha_j\, g_k$$

The first is large for a word whose vector points along the gradient, so less attention there would lower the loss. The second is the gradient of the context, shared out by the weights. A word without attention learns nothing from this step.

## Explanation

`einsum` names the axes, and with `...` in front the same letters serve a sentence and a batch. In `weights @ H` with a batch, NumPy takes `weights` as one matrix that is multiplied with every sentence. The result is `(B, B, d)`: the weights of each sentence applied to each sentence. For `B = 1` it only has an axis too many, and a careless `squeeze` hides the mistake until the batch grows.

In a recurrent network without attention, the gradient of an early word passes through every step after it, and at each step it is multiplied with another matrix. After thirty words, little of it is left or far too much. Through the context vector it takes a single step, whatever the distance is. In a transformer, the same holds between any two positions.

PyTorch derives both gradients by itself. It is worth doing by hand once, because the formula says what the weights mean for learning: they share out not only what is read, but also who is corrected.

## Afterwards

<details>
<summary>How does the gradient of the context vector reach the source words?</summary>

Directly, each word gets it multiplied with its own weight. A word with weight 0 gets nothing.

</details>

<details>
<summary>Why did attention help with long sentences?</summary>

The gradient no longer has to pass through all the steps between two words. It takes one step from the context vector to every word of the source.

</details>

<details>
<summary>What does `(B, J) @ (B, J, d)` compute, and what do you want for a batch?</summary>

It applies the weights of every sentence to every sentence, `(B, B, d)`. You want each sentence with its own weights, `einsum("bj,bjk->bk", …)`.

</details>
