---
name: txf-lm-training-loop
title: The last layer learns a text by heart
tags: [llm, training, gradient]
difficulty: Intermediate
---

## Statement

Before you train a large model on a large text, train a small part on a tiny one. If it cannot learn five words by heart, something is broken, and you know it after a second and not after a day.

Here the part is the last layer. The vectors of the model, `hidden_states`, are given and stay as they are. Only the table $W$ learns, which turns each vector into a score for each word, $z_t = W h_t$. The loss is the mean of $-\log p$ of the next word, over all $N$ positions that have one. With one-hot rows $y_t$ for the right answers, its gradient is

$$\frac{\partial L}{\partial W} = \frac{1}{N} \sum_{t} (p_t - y_t)\, h_t^\top$$

- `train_output_head_one_step(hidden_states, token_ids, output_weight, lr)` makes one step of gradient descent. It returns the new table and the loss that the old one had. `hidden_states` is `(..., T, d)`, `token_ids` is `(..., T)`, `output_weight` is `(V, d)`.
- `train_output_head(hidden_states, token_ids, output_weight, lr, num_steps)` makes `num_steps` such steps. It returns the last table and the list of all losses.

`next_token_cross_entropy_loss(logits, token_ids)` and `softmax_last_axis(Z)` are there for you.

### Example

Each position has a vector of its own, and the table starts with zeros. The first loss is $\log 4$, since the layer knows nothing about its 4 words. After 200 steps it says the right word at every position but the last, which has no answer.

```python
ids = np.array([3, 1, 0, 2, 1])
W, losses = train_output_head(np.eye(5), ids, np.zeros((4, 5)), 5.0, 200)
print([round(losses[i], 4) for i in (0, 1, 10, 199)])
print((np.eye(5) @ W.T).argmax(axis=1)[:-1], ids[1:])
```

```text output
[1.3863, 0.6203, 0.0629, 0.003]
[1 0 2 1] [1 0 2 1]
```

### Rules

- The reported loss is the one before the step, so the first number belongs to the table that you were given.
- The table that is passed in stays as it was. A caller may want to compare.
- With `num_steps = 0`, the table comes back with the same numbers, and the list is empty.

### Hints

<details>
<summary>Hint 1: make it flat first</summary>

For the gradient, it does not matter which text a position belongs to. What are the shapes if you put all positions with an answer below each other?

</details>

<details>
<summary>Hint 2: subtract the right answers</summary>

$p_t - y_t$ is the softmax with 1 taken away at a single place of each row. You do not need a matrix of ones and zeros for that.

</details>

<details>
<summary>Hint 3: a sum of outer products</summary>

$\sum_t a_t h_t^\top$, with the $a_t$ as rows of `A` and the $h_t$ as rows of `H`, is a single matrix product. The result has to be `(V, d)`.

</details>

## Explanation

The gradient reads like an instruction: if a word got too much probability, take some of the vector $h_t$ away from its row, and if it was the right one and got too little, add some. Once the probabilities are right, nothing moves anymore.

`W = W - lr * grad` makes a new array. `W -= lr * grad` would write into the one that the caller still holds. The loss before and after a step could then not be compared, since both would be computed with the new table.

This problem has a single minimum and no traps on the way: the loss is a convex function of $W$. In a whole network, that is no longer true.

A loss that stops above 0 can have a good reason. If two positions have the same vector and different answers, the best that a layer can do is give both words half of the probability, and the loss stays at $\log 2$ there. For a real model, this is the normal case: after "the", many words are right.

Learning a single batch by heart is the first test of every training program. It finds a wrong shift, a wrong sign, a layer that gets no gradient, and a learning rate that is far off.

## Afterwards

<details>
<summary>How do you find out in a few seconds whether a training program can learn at all?</summary>

Train on a single small batch. The loss has to go to nearly 0.

</details>

<details>
<summary>What is the gradient of the loss with respect to the scores of one position?</summary>

The probabilities minus 1 at the right word. For the table, this is multiplied by the vector that went in.

</details>

<details>
<summary>Why can a loss stop above 0, even if training works?</summary>

The same beginning can go on in different ways. Then the best answer is a probability for each, and it costs something each time.

</details>
