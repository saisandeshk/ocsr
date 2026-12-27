---
name: systems-distributed-zero-optimizer-state-sharding
title: Each GPU keeps a slice of the optimizer
tags: [distributed, training, zero]
difficulty: Advanced
---

## Statement

Adam keeps two numbers for every weight, $m$ and $v$. In ordinary data parallelism, every GPU holds all of them, and all hold the same. That is a waste, since nobody but the optimizer ever looks at them. *ZeRO*, stage 1, gives each GPU only a slice. A step then goes like this:

1. Every GPU has its own gradient for all weights. They are averaged, but GPU $r$ needs only the average for its own slice.
2. Each GPU runs Adam on its slice, with its slice of $m$ and $v$.
3. Everybody gets the new slices of all others, and again has all weights.

Write `zero_step(weights, grads, states, t)` for $N$ GPUs. `weights` is $(D,)$: all GPUs have the same. `grads` is $(N, D)$, with the gradient of GPU $r$ in row $r$. `states` is a list with the pair `(m, v)` of each GPU, which holds only its own slice. `t` is the number of the step, from 1.

Return the pair `(new_weights, new_states)`, in the same form: $(D,)$, and a list of pairs.

Two functions are in the starter: [`partition_bounds`](research-zero-partition-bounds), which says where each slice begins and ends, and `adam(w, g, m, v, t)`, which returns the new `(w, m, v)` for arrays of any length.

### Example

Five weights on two GPUs. One keeps the state of three weights, the other of two. The new weights are the same as with one GPU that keeps everything.

```python
rng = np.random.default_rng(0)
weights, grads = np.zeros(5), rng.normal(size=(2, 5))
sliced = [(np.zeros(3), np.zeros(3)), (np.zeros(2), np.zeros(2))]
new, states = zero_step(weights, grads, sliced, t=1)
whole, _, _ = adam(weights, grads.mean(axis=0), np.zeros(5), np.zeros(5), 1)
print(np.allclose(new, whole), [m.shape for m, v in states])
```

```text output
True [(3,), (2,)]
```

### Rules

- The slice of GPU $r$ is `partition_bounds(D, N, r)`.
- There can be more GPUs than weights. Then some slices are empty, and so are their arrays.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: what one GPU does</summary>

Write down everything that GPU $r$ needs for its own step: its slice of the weights, of the averaged gradient, and its state. All of them have the same length.

</details>

<details>
<summary>Hint 2: from the slices to the whole</summary>

The slices lie in order, without gaps. What does `np.concatenate` make of them?

</details>

## Theory

### Why Adam can be cut into slices

Adam treats every weight by itself. The new weight number 7 depends on the old weight 7, its gradient, its $m$ and its $v$, and on nothing else. So it does not matter who computes it, and the result is the same to the last bit. Whatever looks at all weights at once cannot be cut without more ado: clipping by the length of the whole gradient, for instance, needs one more sum over all GPUs.

### What it saves, and what it does not cost

With 16-bit weights and gradients (2 bytes each) and an optimizer in 32 bits, which keeps $m$, $v$ and an exact copy of the weights (12 bytes), one weight takes 16 bytes. Three quarters of that belong to the optimizer. With $N$ GPUs, $4 + 12 / N$ bytes are left.

The traffic does not grow. An all-reduce [consists of two halves](dist-all-reduce): a reduce-scatter, after which each GPU has one piece of the sum, and an all-gather, which hands the pieces to all. ZeRO puts the step of the optimizer between the two halves. Gradients travel in the first half, new weights in the second, and the number of bytes is the same.

## Explanation

The average over the GPUs is taken only for the slice, `grads[:, start:end].mean(axis=0)`. In a real program, this is the reduce-scatter, and the full average never exists anywhere.

Each GPU needs the same `t`, since the corrections of Adam at the start depend on it.

When such a run is saved, every GPU writes its own slice. To go on with another number of GPUs, the slices [have to be cut anew](dist-distributed-checkpoint).

In PyTorch, `ZeroRedundancyOptimizer` does stage 1. DeepSpeed and FSDP go further and also cut [the gradients and the weights](research-zero-memory-per-gpu).

## Afterwards

<details>
<summary>What does stage 1 of ZeRO spread over the GPUs, and what stays complete on each?</summary>

The state of the optimizer is spread. Weights and gradients stay complete on each GPU.

</details>

<details>
<summary>Why does an Adam step give the same result when it is cut into slices?</summary>

Every weight is updated on its own, from its own gradient and its own state. No other weight takes part.

</details>

<details>
<summary>Why does stage 1 of ZeRO need no more traffic than an ordinary all-reduce?</summary>

It uses the two halves of the all-reduce: the first for the gradients, each GPU getting its slice of the sum, and the second for the new weights.

</details>
