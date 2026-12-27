---
name: dl-training-assemble-training-loop
title: The training loop, with nothing hidden
tags: [deep-learning, training]
difficulty: Intermediate
---

## Statement

Forward, loss, backward, step: the same four moves for every batch, from a single linear layer to the largest language model. In PyTorch each is one line that hides its work. Here you see all of it, for the smallest network there is.

**The loss.** `mse_loss_and_grad(pred, target)` returns the mean of the squared errors over all $n$ elements, as a `float`, and its gradient for `pred`:

$$L = \frac{1}{n} \sum_i (p_i - t_i)^2 \qquad \frac{\partial L}{\partial p_i} = \; ?$$

**One epoch.** `train_one_epoch(loader, weight, bias, lr)` walks through the loader once. For every batch it takes one step of gradient descent with the learning rate `lr`, and the next batch already uses the new values.

| | |
| --- | --- |
| `loader` | gives pairs `(x, y)`, `(batch, in)` and `(batch, out)` |
| `weight`, `bias` | `(out, in)` and `(out,)` |
| returns | `(weight, bias, loss)`: the new arrays and a `float` |

The `loss` is the mean over all examples of the epoch, each with the loss it had before the step of its batch.

The starter brings `linear_forward(x, weight, bias)` and `linear_backward(grad_output, x, weight)` along. The second returns the gradients for input, weight and bias.

### Example

The points lie on the line $y = 2x + 1$. The loop starts at 0 and finds it.

```python
x = np.array([[0.0], [1.0], [2.0], [3.0]])
y = 2 * x + 1
batches = [(x[:3], y[:3]), (x[3:], y[3:])]
weight, bias = np.zeros((1, 1)), np.zeros(1)
for epoch in range(201):
    weight, bias, loss = train_one_epoch(batches, weight, bias, lr=0.05)
    if epoch in (0, 1, 200):
        print(epoch, round(loss, 4), weight.round(2), bias.round(2))
```

```text output
0 16.04 [[2.05]] [0.84]
1 0.0102 [[2.05]] [0.85]
200 0.0 [[2.]] [1.]
```

### Rules

- The last batch of an epoch is often smaller. Its examples count as much as all others in the `loss`, and no more.
- `weight` and `bias` as they are passed in stay unchanged. Return new arrays.
- `loader` can be walked through once only, and need not have a length.

### Hints

<details>
<summary>Hint 1: the order of the moves</summary>

What does `linear_backward` need, and who provides it? Write the calls for one batch from the last to the first, and you have the body of the loop.

</details>

<details>
<summary>Hint 2: the gradient of a mean</summary>

$p_i$ appears in one term of the sum only. Do not forget what stands in front of the sum: with `(batch, out)`, how many elements does it divide by?

</details>

<details>
<summary>Hint 3: a mean of means</summary>

Three examples with a mean of 1 and one example with 5: the mean over all four is 2, not 3. What do you have to add up along the way, besides the losses?

</details>

## Explanation

Each batch does the same four things, in an order that follows from what each needs. The gradients are computed with the weights of the forward pass, and only then do the weights move.

`weight = weight - lr * grad` makes a new array. `weight -= lr * grad` would change the caller's array, and a comparison of before and after would then show no difference.

Averaging the losses of the batches is right only if all are equally large. With 1000 examples in batches of 64, the last one has 40. The error is small and never noticed, until a last batch with a single odd example makes the curve jump.

The loss of an epoch is a mixture: the first batches were measured with older weights than the last. It says how training went, not how good the final weights are. For that you measure once more, on validation data.

In PyTorch the body reads `loss = loss_fn(model(x), y)`, `optimizer.zero_grad()`, `loss.backward()`, `optimizer.step()`. The call of `zero_grad` has no counterpart here, because our gradients are new arrays in every step, while PyTorch adds to the old ones.

## Afterwards

<details>
<summary>What are the moves of one training step, in order?</summary>

Forward pass, loss, gradients, step. In PyTorch the old gradients have to be cleared as well, any time before `backward()`.

</details>

<details>
<summary>How do you compute the loss of an epoch when the batches differ in size?</summary>

Multiply the mean of each batch by its number of examples, add up, and divide by the number of all examples.

</details>

<details>
<summary>The training loss of an epoch is higher than the validation loss after it. How can that be?</summary>

It was measured along the way, mostly with older and worse weights, and perhaps with dropout switched on. The validation loss uses the weights at the end of the epoch.

</details>
