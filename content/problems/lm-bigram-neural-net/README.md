---
name: lm-bigram-neural-net
title: The same table, learned instead of counted
tags: [language-models, training]
difficulty: Advanced
---

## Statement

A table of counts needs no training. So why would one learn it? Because counting stops working when the context gets longer, and learning goes on. This problem takes the step from one to the other where you can check it: a tiny network learns to predict the next symbol, and in the end it knows what the [counts](lm-laplace-smoothing) know.

The network has one matrix `W` of the shape `(V, V)`. For the symbol $x$ it reads row $x$ as the scores of all next symbols, and the softmax makes probabilities of them. The loss is the mean of $-\log p$ of the symbols that really came.

`xs` and `ys` are arrays of whole numbers with the shape `(n,)`: the first and the second symbol of each pair.

- `bigram_net_loss(W, xs, ys)` returns the loss, a `float`.
- `bigram_net_gradient(W, xs, ys)` returns its gradient for `W`, in the shape `(V, V)`.
- `train_bigram_net(xs, ys, V, steps, lr)` starts with `W` full of zeros, takes that many steps of gradient descent, and returns `W`.

### Example

After symbol 0 came 0 once and 1 three times. After 1 always came 0. The network finds both out.

```python
xs, ys = np.array([0, 0, 0, 0, 1, 1]), np.array([0, 1, 1, 1, 0, 0])
W = train_bigram_net(xs, ys, V=2, steps=2000, lr=2.0)
p = np.exp(W) / np.exp(W).sum(axis=1, keepdims=True)
print(p.round(3))
before = bigram_net_loss(np.zeros((2, 2)), xs, ys)
print(round(before, 3), round(bigram_net_loss(W, xs, ys), 3))
```

```text output
[[0.25 0.75]
 [1.   0.  ]]
0.693 0.375
```

### Rules

- The same symbol appears many times in `xs`. Every pair adds its share to the gradient of its row.
- The gradient is that of the mean, so it is divided by $n$.
- Large scores give no `inf` and no `nan`. What is passed in is not changed.

### Hints

<details>
<summary>Hint 1: reading a row</summary>

`W[xs]` gives the rows of all pairs at once. Which shape does it have? From there on it is the loss of a classifier.

</details>

<details>
<summary>Hint 2: the gradient for the scores</summary>

For one pair it is the probabilities, less 1 at the symbol that came. That is an array of the shape `(n, V)`. Which row of the gradient for `W` does each of its rows belong to?

</details>

<details>
<summary>Hint 3: several shares for one row</summary>

`grad[xs] += share` keeps only the last share of each row. `np.add.at` adds all of them.

</details>

## Theory

### A matrix product that nobody computes

One often reads that the network multiplies `W` by a vector that is 1 at the place of the symbol and 0 everywhere else. The product of such a vector with a matrix is one of its rows. So the network looks up a row, as an embedding does, and that is why the first layer of a language model costs almost nothing.

### Why it ends at the counts

The gradient for row $a$ is the sum over all pairs that begin with $a$. It is 0 when, for each $b$, the probability adds up to as much as there were pairs $ab$, so when

$$n_a \, p(b \mid a) = \text{count}(a, b)$$

That is the share of $b$ among all pairs with $a$: the table of counts. With more context, the table would not fit into any memory. The network then needs other weights than one row for each context, and what it learns about one of them helps with the others.

## Explanation

A row for which there is no pair gets no gradient and stays at 0. After the softmax that means the same probability for all symbols, as for counts with smoothing.

Where counting gives a probability of exactly 0, the network never arrives. The score would have to go to $-\infty$, and it goes there slower and slower. So training smooths by itself, the more so the earlier you stop.

The same symbol appears many times in `xs`. `grad[xs] += share` reads the rows, adds, and writes them back, and for a row that comes up twice only the last sum is left. The gradient is then too small, the loss still falls, and nothing looks wrong.

## Afterwards

<details>
<summary>What does multiplying a matrix by a one-hot vector do, and what does one write instead?</summary>

It picks out one row. One writes `W[x]`, which reads the row without multiplying anything.

</details>

<details>
<summary>Where does a network with one row of weights for each symbol end up when it is trained long enough?</summary>

At the shares that one gets by counting the pairs. There the gradient is 0.

</details>
