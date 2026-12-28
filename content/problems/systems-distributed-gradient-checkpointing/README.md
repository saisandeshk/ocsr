---
name: systems-distributed-gradient-checkpointing
title: Forget it, and compute it again
tags: [performance, memory, training]
difficulty: Intermediate
---

## Statement

For the way back, a network needs the input of every layer. With 100 layers, 100 large arrays wait in the memory while the forward pass goes on. But they need not wait. If one keeps only every tenth, the others can be computed again when their turn comes: from the last one that was kept, ten layers forward. This takes one more forward pass in total, and a fraction of the memory.

Write `checkpointed_grads(layers, x, grad_out, every)`. The layers have two methods: `forward(x)` gives the output, and `backward(x, grad_out)` the pair (gradient of the input, gradient of the weights). `grad_out` is the gradient of the loss at the output of the last layer. Return the list of the gradients of the weights, first layer first.

1. *Forward:* go through all layers and keep only the inputs of the layers 0, `every`, 2 · `every`, ….
2. *Backward:* take the segments from the last to the first. For each one, run its layers forward again from the input that was kept, and keep the inputs inside of the segment. Then go back through it, and let go of these arrays.

### Example

```python
rng = np.random.default_rng(0)
layers = [Layer(rng.normal(0, 0.2, (32, 32))) for _ in range(9)]
x, g = rng.normal(size=(2, 16, 32))
whole = checkpointed_grads(layers, x, g, every=9)
parts = checkpointed_grads(layers, x, g, every=3)
print(all(np.array_equal(a, b) for a, b in zip(whole, parts)))
print(len(parts), parts[0].shape)
```

```text output
True
9 (32, 32)
```

The gradients are the same bits.

### Rules

- With $L$ layers, `forward` is called at most $2L$ times and `backward` $L$ times.
- At any moment, at most $\lceil L/k \rceil + k + 2$ arrays of layer outputs and inputs are alive, for $k$ = `every`. The gradients do not count.
- `every` is at least 1, and need not divide the number of layers.
- `Layer` is in the starter.

### Hints

<details>
<summary>Hint 1: what is a segment?</summary>

The layers from `start` to `start + every`, or to the end. The input of layer `start` was kept. Which inputs do the other layers of the segment need?

</details>

<details>
<summary>Hint 2: the gradient runs through</summary>

The gradient of the input of one segment is the gradient of the output of the segment before it. One variable carries it from the end to the beginning.

</details>

<details>
<summary>Hint 3: letting go</summary>

An array is freed when no name and no list refers to it any more. A list that is made anew for each segment frees the old one. A list with all inputs does not.

</details>

## Theory

### How many should be kept?

With $L$ layers and segments of the length $k$, about $L/k$ inputs are kept all the time, and $k$ more while a segment is worked on. The sum $L/k + k$ is smallest for $k = \sqrt L$, and then it is $2\sqrt L$. For 100 layers, that makes 20 arrays instead of 100.

The price: every layer runs forward twice. A backward pass costs about two forward passes, so a step takes 4 units of work instead of 3, a third more.

One can go on: use the same trick inside of each segment. Then the memory grows only with $\log L$, and the work with $\log L$ too.

## Explanation

The second forward pass has to give exactly the same numbers as the first one. For layers with dropout, that means the same random mask, so the state of the generator is saved with the kept input. PyTorch's `torch.utils.checkpoint` does this.

A small thing in the solution: the outputs of the last layer of a segment are not needed in the second pass, since the next segment has been dealt with already. So its last layer need not run forward again, and that saves one call per segment.

It is worth it when the memory is the limit: a larger batch, a longer text, a larger model on the same card. If everything fits, it only makes the training slower.

## Afterwards

<details>
<summary>What does gradient checkpointing trade, and how much?</summary>

Time for memory. One more forward pass per step, about a third more time, and instead of the inputs of all L layers only about $2\sqrt L$ are kept.

</details>

<details>
<summary>What must be true for the second forward pass, and what endangers it?</summary>

It has to give the same numbers as the first one. Dropout breaks this unless the state of the random generator is saved and restored.

</details>
