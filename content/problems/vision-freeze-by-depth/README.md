---
name: vision-freeze-by-depth
title: Run the frozen part only once
tags: [transfer-learning, training]
difficulty: Beginner
---

## Statement

A network that was trained on a million photos already knows edges, fur and wheels. For 500 pictures of screws, you keep all of it as it is, *frozen*, and train only a new last layer, the head. Since the frozen part never changes, it gives the same features for the same picture in every epoch. Whoever runs it in every epoch computes the same numbers fifty times. It is enough to run it once and to keep the features.

Write `train_head(body, X, y, classes, epochs, lr, batch=64)`. `body(X)` is the frozen network: it maps a table of $K$ pictures to features with the shape $(K, D)$. `y` holds the $N$ labels, 0 to `classes - 1`.

1. Run the body once over all pictures, in pieces of at most `batch` rows, and keep the features $H$, shape $(N, D)$.
2. Train the head by plain gradient descent on all features at once, for `epochs` steps. It is a table of weights $W$ with the shape $(D, \text{classes})$ that begins at 0. With the probabilities $P = \text{softmax}(HW)$ for each row and the labels as one-hot rows $Y$, a step is

$$W \leftarrow W - \text{lr} \cdot \frac1N H^\top (P - Y)$$

Return a function `predict(X)` that gives the class for each of $K$ new pictures, as an integer array.

### Example

The body is a stand-in: a fixed random layer. What counts is how often it runs.

```python
rng = np.random.default_rng(0)
y = rng.integers(0, 3, 300)
X = rng.normal(size=(300, 20)) + 1.5 * np.eye(20)[y]
calls, W = [], rng.normal(size=(20, 64))
body = lambda X: (calls.append(len(X)), np.tanh(X @ W))[1]
predict = train_head(body, X, y, classes=3, epochs=200, lr=0.5)
print(calls)
print((predict(X) == y).mean().round(2))
```

```text output
[64, 64, 64, 64, 44]
0.89
```

200 epochs, and each picture went through the body once.

### Rules

- `body` never gets more than `batch` rows at a time, in the training as well as in `predict`.
- The result does not depend on `batch`.
- Of equally large scores, the lowest class wins. `softmax` is in the starter. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the same function twice</summary>

Running the body in pieces is needed for the training and for new pictures. Write it once.

</details>

<details>
<summary>Hint 2: labels as rows</summary>

`np.eye(classes)[y]` turns the labels into one-hot rows.

</details>

## Theory

### What freezing saves

The body of a usual network has more than 99 % of the work. With $E$ epochs, training everything takes about $3E$ units of work for each picture: a forward pass, and a backward pass that costs twice as much. With kept features, it is one unit in total. For 50 epochs, that is 150 times less, and a laptop is enough.

### When is it allowed?

Only if the features of a picture never change. That rules out two things:

- *Random changes of the pictures.* If each epoch sees each picture cut or mirrored in a new way, its features are new as well. One can keep the features of a few fixed variants instead.
- *Layers that behave differently in training.* Dropout and batch norm in the body have to be in their mode for use. A frozen batch norm that goes on updating its running mean is a frequent and silent mistake.

## Explanation

After the first line, the pictures are not needed any more. Everything else is a softmax regression on the table $H$.

In PyTorch, one freezes with `requires_grad = False` for each parameter of the body, plus `body.eval()`. That stops the gradients. It does not stop the running of the body in each epoch. For this, you have to keep the features yourself.

A head on frozen features is the first thing to try for a small data set. It is fast, it can hardly overfit, and its score tells you what the [finer methods](vision-layerwise-lr-decay) have to beat.

## Afterwards

<details>
<summary>Why can the features of a frozen network be computed once and kept?</summary>

The network does not change, so the same picture always gives the same features, as long as the picture is not changed at random and layers such as dropout are switched off.

</details>

<details>
<summary>You freeze a network in PyTorch with requires_grad = False. What is still missing?</summary>

`eval()`. Otherwise dropout stays on, and batch norm goes on changing its running mean and variance.

</details>
