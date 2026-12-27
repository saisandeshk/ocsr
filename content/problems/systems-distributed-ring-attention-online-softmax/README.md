---
name: systems-distributed-ring-attention-online-softmax
title: Keys that travel around a ring
tags: [distributed, attention, long-context]
difficulty: Advanced
---

## Statement

A text of a million tokens does not fit into one GPU. Cut it into $P$ blocks and give one to each. But every query wants to look at every key, and most keys are on other GPUs. Fetching them all would need the memory that nobody has.

*Ring Attention* lets the keys travel. Each GPU keeps its own queries for the whole time. In every step, it uses the block of keys and values that it has at the moment, and then passes it on to the next GPU and gets another one from the GPU before. After $P$ steps, each query has seen each key, and no GPU ever had more than one foreign block.

At the start, GPU $r$ has block $r$. After each step, GPU $r$ gives its block to GPU $r + 1$, and the last one gives its block to GPU 0.

Write two functions.

- `block_at(rank, step, P)` returns the number of the block that GPU `rank` uses in step `step`, both counted from 0.
- `ring_attention(Qs, Ks, Vs)` returns a list with the output of each GPU. The three lists have one array for each GPU: `Qs[r]` is $(B_r, d)$, `Ks[r]` is $(T_r, d)$ and `Vs[r]` is $(T_r, d_v)$. The output of GPU $r$ is $(B_r, d_v)$: what its queries get from attention over the keys and values of all GPUs.

The starter brings along what you need for the blocks: `empty_state(B, d_v)`, `absorb(state, Q, K, V)` and `finish(state)` from [attention piece by piece](research-fa2-deferred-normalization). `absorb` returns the state after another block, and `finish` returns the output.

### Example

Four GPUs: the rows are the steps, and the columns the GPUs. Then six tokens on three GPUs, compared with attention on a single one.

```python
for step in range(4):
    print([block_at(rank, step, 4) for rank in range(4)])
rng = np.random.default_rng(0)
Q, K, V = (rng.normal(size=(6, 4)) for _ in range(3))
parts = ring_attention(np.split(Q, 3), np.split(K, 3), np.split(V, 3))
[alone] = ring_attention([Q], [K], [V])
print([p.shape for p in parts], np.allclose(np.vstack(parts), alone))
```

```text output
[0, 1, 2, 3]
[3, 0, 1, 2]
[2, 3, 0, 1]
[1, 2, 3, 0]
[(2, 4), (2, 4), (2, 4)] True
```

### Rules

- The blocks may have different lengths. Each has at least one token.
- There is no mask: every query may look at every key.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: where did it come from?</summary>

In step 1, GPU 2 has the block that GPU 1 had in step 0. And in step 2, the one that GPU 1 had in step 1. Go back like this to step 0.

</details>

<details>
<summary>Hint 2: what belongs to a GPU?</summary>

Its queries and its state. Both stay where they are for all steps. Only keys and values move.

</details>

## Theory

### What moves, and what does not

One could let the queries travel instead. Then their state would have to go with them, and the next GPU could not begin before it is complete. Keys and values are only read. A GPU can pass them on while it still computes with them.

### Hiding the transfer

While a GPU computes with one block, the next one can already be on its way. With $c$ tokens in each block, the arithmetic of a step grows with $c^2$, because $c$ queries meet $c$ keys, while the transfer grows only with $c$. So for large enough blocks, the transfer is hidden behind the arithmetic, and the ring costs almost nothing.

The memory for keys and values is two blocks: the one in use, and the one that is arriving. It does not grow with the length of the text if one adds GPUs along with it.

## Explanation

The step in which a query sees a key is different on every GPU. That does no harm, since the state takes the blocks in any order. This is the property that makes the ring possible: the result does not depend on the order of the keys.

In Python, `(rank - step) % P` is never negative. In C or JavaScript, one has to add $P$ first.

This is a simulation in one process, where any GPU could look into any list. A real program sends and receives: `ppermute` in JAX, or `isend` and `irecv` in PyTorch.

With a causal mask, a GPU with the first part of the text has little to do, because most blocks lie in its future, and the last one has a lot. Striped Attention gives every GPU tokens from all parts of the text, so that the work is even.

## Afterwards

<details>
<summary>In Ring Attention, what stays on its GPU, and what travels?</summary>

The queries and the results so far stay. The blocks of keys and values go around the ring.

</details>

<details>
<summary>Why do larger blocks make it easier to hide the transfers?</summary>

With $c$ tokens in a block, the arithmetic of a step grows with $c^2$ and the transfer only with $c$.

</details>

<details>
<summary>GPUs 0 to 7 form a ring, and each passes its block to the next number. Which block does GPU 2 have after 5 steps?</summary>

$(2 - 5) \bmod 8 = 5$.

</details>
