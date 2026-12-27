---
name: systems-distributed-dataparallel-vs-distributeddataparallel
title: Many small gradients make one large one
tags: [distributed, training, gradients]
difficulty: Intermediate
---

## Statement

In *data parallelism*, every GPU has a full copy of the model and works on its own part of the batch. Then the gradients are averaged, and every copy takes the same step. If this is done right, the result is the same as if one large GPU had seen the whole batch.

There is one trap. Each GPU knows the *mean* gradient of its own examples. If the parts have different sizes, as at the end of an epoch, the plain average of these means is not the mean over all examples.

The model is linear, $\hat y = Xw$, with the mean squared error over $n$ examples:

$$L = \frac{1}{n} \lVert Xw - y \rVert^2, \qquad \nabla L = \frac{2}{n} X^\top (Xw - y)$$

Write two functions.

- `local_gradient(w, X, y)` returns this gradient for the examples of one GPU. `w` is $(D,)$, `X` is $(n, D)$ and `y` is $(n,)$.
- `parallel_step(weights, parts, lr)` does one step on all GPUs. `weights` is a list with the weights of each GPU, and `parts` a list with the pair `(X, y)` of each. Every GPU computes the gradient of its own part with its own weights. Combine the gradients so that the result is the gradient over all examples, and return the list of the new weights, one array for each GPU: old weights minus `lr` times this gradient.

### Example

Three examples on two GPUs: one has two of them, the other has one. The step is the same as with all three on a single GPU. The plain average of the two gradients would lead to -2.45.

```python
X, y = np.array([[1.0], [2.0], [3.0]]), np.array([0.0, 0.0, 0.0])
w = np.array([1.0])
parts = [(X[:2], y[:2]), (X[2:], y[2:])]
print([float(local_gradient(w, *part)[0]) for part in parts])
print([new.round(3) for new in parallel_step([w, w], parts, lr=0.3)])
print([new.round(3) for new in parallel_step([w], [(X, y)], lr=0.3)])
```

```text output
[5.0, 18.0]
[array([-1.8]), array([-1.8])]
[array([-1.8])]
```

### Rules

- A GPU may have no examples at all. Its gradient is then 0 in every place. At least one GPU has an example.
- The weights of the GPUs are equal before the step, and have to be equal after it.
- The new weights are new arrays, one for each GPU. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from a mean back to a sum</summary>

A mean over $n$ examples, times $n$, is their sum. Sums of different parts may be added. What do you have to divide by at the end?

</details>

<details>
<summary>Hint 2: what has to travel between the GPUs?</summary>

The gradients, and one more number from each GPU.

</details>

## Theory

### Why it is exact

The loss is a mean over examples, and so is its gradient. A sum can be cut into parts. With $n_r$ examples on GPU $r$ and $n = \sum_r n_r$,

$$\nabla L = \frac{1}{n} \sum_{r} \sum_{i \in r} \nabla L_i = \sum_r \frac{n_r}{n}\, g_r$$

where $g_r$ is the mean gradient of GPU $r$. If all parts are equally large, each weight $n_r / n$ is one over the number of GPUs, and the plain average is right.

### Why the copies never drift apart

All copies start with the same weights and take the same step, so they are the same afterwards, and so on for a million steps. Nobody ever sends the weights again. It also means that a single different bit, for example from a GPU with other random numbers for its starting weights, stays forever.

## Explanation

PyTorch's `DistributedDataParallel` takes the plain average. It does not know how many examples each GPU had. This is why `DistributedSampler` repeats some examples until all parts have the same size. In language models, the same trap hides elsewhere: the loss is a mean over *tokens*, and padding or masked tokens leave a different number of them on each GPU. Then one has to sum the losses, and divide by the number of tokens on all GPUs.

`torch.nn.DataParallel`, the older class with nearly the same name, reaches the same result in another way. One process sends the whole model from the first GPU to all others in every step, and collects their outputs and gradients there. The first GPU has to send and receive for all, and it needs the most memory. The newer class sends only gradients, and [around a ring](dist-all-reduce), so that no GPU has more to do than another.

## Afterwards

<details>
<summary>Two GPUs have the mean gradients g1 of 6 examples and g2 of 2. What is the mean over all 8?</summary>

$\frac{6}{8} g_1 + \frac{2}{8} g_2$. The plain average would give each of the two examples three times the weight of each of the six.

</details>

<details>
<summary>Why do the copies of a model stay equal, although their weights are never compared?</summary>

They start equal and all take the same step, since the averaged gradient is the same for all.

</details>

<details>
<summary>Data parallelism with a language model: over what should the loss be averaged?</summary>

Over all tokens on all GPUs that count for the loss. The numbers of such tokens differ from GPU to GPU, so averaging the means is not the same.

</details>
