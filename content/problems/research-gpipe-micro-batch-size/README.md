---
name: research-gpipe-micro-batch-size
title: Stages that only pass messages
tags: [distributed, pipelines, backpropagation, papers]
difficulty: Advanced
---

## Statement

When a model is cut into stages, each GPU knows only its own layers. It gets numbers from the GPU before and sends numbers to the next one, and in the backward pass the same in the other direction. This is enough for exact training, because the chain rule needs nothing else. And the batch can go through in small pieces, one after the other, if the gradients are added up.

Write the class `Stage` and the function `train_step`. A stage computes $y = \tanh(xW)$ with its own $W$. It has two fields that you fill: `grad`, the gradient for `W` so far, of the same shape and 0 at the beginning, and `kept`, a dictionary with what it still needs for the backward pass, by the number of the micro-batch.

- `stage.forward(i, x)` returns $y$ for micro-batch `i` and keeps what the way back will need. `x` is $(n, d_\text{in})$, `W` is $(d_\text{in}, d_\text{out})$.
- `stage.backward(i, dy)` gets the gradient of the loss for the $y$ of micro-batch `i`. It adds the gradient for `W` to `grad`, removes micro-batch `i` from `kept`, and returns the gradient for its $x$.
- `train_step(stages, X, Y, micro)` cuts `X` and `Y` into `micro` pieces with `np.array_split`, sends all through the stages, and then all back. It returns the loss as a `float`. Afterwards, the field `grad` of each stage holds the gradient of this loss.

The loss is the mean over all $N$ examples of the batch: $L = \frac{1}{N} \sum_{n} \lVert \hat y_n - y_n \rVert^2$, where $\hat y$ is what the last stage returns.

### Example

Two stages and five examples. In one piece or in three, the loss and the gradients are the same.

```python
rng = np.random.default_rng(0)
W1, W2 = rng.normal(size=(3, 4)), rng.normal(size=(4, 2))
X, Y = rng.normal(size=(5, 3)), rng.normal(size=(5, 2))
for micro in (1, 3):
    stages = [Stage(W1), Stage(W2)]
    loss = train_step(stages, X, Y, micro)
    print(round(loss, 6), stages[0].grad[0].round(4), len(stages[0].kept))
```

```text output
3.406137 [-0.1817  0.0734  0.0206 -0.1131] 0
3.406137 [-0.1817  0.0734  0.0206 -0.1131] 0
```

### Rules

- With $\tanh' = 1 - \tanh^2$ and $e = dy \cdot (1 - y^2)$, number by number, the gradients of a stage are $x^\top e$ for `W` and $e W^\top$ for `x`.
- The pieces may have different numbers of examples, and `micro` is at most $N$.
- The micro-batches of a stage can come back in any order.
- `W`, `X` and `Y` are not changed. A second step adds its gradients to those of the first.

### Hints

<details>
<summary>Hint 1: what does the way back need?</summary>

Look at the two formulas for the gradients. Which numbers from the forward pass stand in them?

</details>

<details>
<summary>Hint 2: where the way back begins</summary>

The gradient of the loss for one output is $\frac{2}{N}(\hat y - y)$. Is $N$ the number of examples in the piece or in the whole batch?

</details>

<details>
<summary>Hint 3: the message in both directions</summary>

What one stage returns from `forward` is the `x` of the next. What a stage returns from `backward` is the `dy` of the one before.

</details>

## Theory

### Why two kinds of messages are enough

Let $x_1$ be the input of the first stage, $x_2 = f_1(x_1)$ that of the second, and so on. For the weights of stage $k$, the chain rule says

$$\frac{\partial L}{\partial W_k} = \frac{\partial L}{\partial x_{k+1}} \cdot \frac{\partial x_{k+1}}{\partial W_k}$$

The second factor is a matter of stage $k$ alone. The first one comes from stage $k + 1$, and it sums up everything that happens after stage $k$. Nobody has to know how many stages follow or what they compute.

### Why cutting the batch changes nothing

The loss is a sum over the examples, divided by $N$. So the gradient is a sum of parts, one for each micro-batch, and it does not matter how the examples are grouped or in which order the parts are added. This holds as long as no layer mixes the examples of a batch. Batch norm does, and with it, the result depends on how the batch was cut.

## Explanation

Dividing by the size of the piece instead of $N$ is the most common mistake. With equal pieces, it gives a gradient that is too large by the factor $m$. The code runs, and the model trains with a learning rate that nobody has chosen.

The dictionary `kept` is the memory for activations. During the forward part it grows to `micro` entries on each stage, because GPipe does all forward passes first. With [another order](dist-pipeline-parallelism), it stays smaller, and this class would work for it without a change.

GPipe (Huang and others, 2018) keeps only $x$ and computes $y$ again in the backward pass. For a stage with many layers, this saves most of the memory for about a third more arithmetic.

## Afterwards

<details>
<summary>What does a stage of a pipeline send forward, and what does it send back?</summary>

Forward its activations, and back the gradient of the loss for its input.

</details>

<details>
<summary>You cut a batch into micro-batches and add up their gradients. What do you have to divide the loss of each by?</summary>

By the number of examples in the whole batch, not in the micro-batch.

</details>

<details>
<summary>Which common layer makes the result depend on how the batch is cut?</summary>

Batch norm. It uses the mean and the variance of the examples that go through together.

</details>
