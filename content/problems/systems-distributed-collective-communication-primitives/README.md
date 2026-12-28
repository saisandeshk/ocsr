---
name: systems-distributed-collective-communication-primitives
title: Six ways to talk to everyone
tags: [distributed, communication]
difficulty: Beginner
---

## Statement

Programs that run on many graphics cards talk to each other in a handful of fixed patterns, always all cards together. Each has a name that you will meet in every library and every paper, and most mistakes come from taking the wrong one. The best way to keep them apart is to write them once.

$P$ cards, called *ranks* and numbered from 0. What they hold is a list with one array for each rank. Each function gets such a list and returns a new one: what the ranks hold afterwards.

| function | before | afterwards |
| --- | --- | --- |
| `broadcast(arrays, root)` | rank `root` has an array | everyone has it |
| `scatter(arrays, root)` | rank `root` has a long array | rank $r$ has piece $r$ of it |
| `all_gather(arrays)` | rank $r$ has piece $r$ | everyone has all pieces, one after the other |
| `all_reduce(arrays)` | everyone has an array of the same shape | everyone has the sum of all |
| `reduce_scatter(arrays)` | everyone has an array of the same shape | rank $r$ has piece $r$ of the sum |
| `all_to_all(arrays)` | everyone has an array | rank $r$ has piece $r$ of *everybody*, one after the other |

Pieces are made by cutting an array along its first axis into $P$ equal parts.

### Example

Three ranks with six numbers each.

```python
ranks = [np.arange(6) + 10 * r for r in range(3)]
print(scatter(ranks, root=1))
print(all_reduce(ranks)[2], reduce_scatter(ranks)[2])
print(all_to_all(ranks)[0])
again = all_gather(reduce_scatter(ranks))
print(all(np.array_equal(a, b) for a, b in zip(again, all_reduce(ranks))))
```

```text output
[array([10, 11]), array([12, 13]), array([14, 15])]
[30 33 36 39 42 45] [42 45]
[ 0  1 10 11 20 21]
True
```

### Rules

- The first axis can be divided by $P$ wherever pieces are cut. `all_gather` takes pieces of any length, also of different ones.
- What the other ranks hold in `broadcast` and `scatter` does not matter. It can be `None`.
- Every rank has memory of its own: if one rank changes its new array, no other one sees it, and the arrays that were passed in do not change either.

### Hints

<details>
<summary>Hint 1: pieces</summary>

`np.split(array, P)` cuts an array into $P$ equal parts. They are views into the array, and not copies.

</details>

<details>
<summary>Hint 2: the same object in every place</summary>

`[total] * P` is a list with $P$ times *the same* array. What happens to the others if one rank writes into it?

</details>

<details>
<summary>Hint 3: a table that is turned around</summary>

For `all_to_all`, write down the pieces as a table: row $s$ for the sender, column $r$ for the receiver. What does rank $r$ have to read?

</details>

## Theory

### Where each one is used

- *Broadcast*: all cards begin with the same weights.
- *Scatter*: one card has loaded the data and gives everyone a part.
- *All-gather*: each card has computed [some columns](research-megatron-column-shard) of a result, and all need the whole.
- *All-reduce*: each card has gradients from its part of the batch, and all need [their sum](systems-distributed-data-parallelism-gradient-averaging).
- *Reduce-scatter*: the same, but each card [updates only a part](systems-distributed-zero-optimizer-state-sharding) of the weights.
- *All-to-all*: each word goes to the card on which [its expert](txf-llmeng-mixture-of-experts) lives.

### One is made of two others

The last line of the example is no accident. An all-reduce is a reduce-scatter, followed by an all-gather. That is how it is really done, since in both halves every card sends equally much. Nobody becomes the bottleneck. The [ring](dist-all-reduce) consists of these two halves.

They also come in pairs for the way back. The gradient of a broadcast is a sum, and that of an all-gather is a reduce-scatter. If one goes forward with one of them, one has to go back with its partner.

## Explanation

All ranks have to call the same function in the same order. If one rank calls an all-reduce and another one a broadcast, or none at all because its data ran out, everybody waits forever, without any message. This is the most common reason why a large training hangs.

In PyTorch, these are `dist.broadcast`, `dist.all_reduce` and so on, and they work *in place*: the array that is passed in holds the result. That saves memory and is a source of surprises. Here, everything is new, as in JAX.

## Afterwards

<details>
<summary>What is the difference between all-reduce and reduce-scatter?</summary>

After an all-reduce, everyone has the whole sum. After a reduce-scatter, everyone has one piece of it.

</details>

<details>
<summary>How is an all-reduce put together from two other patterns?</summary>

A reduce-scatter, and then an all-gather. In both, every card sends the same amount, so none is the bottleneck.

</details>

<details>
<summary>What happens if one card calls another pattern than the others?</summary>

All of them wait for each other forever, without an error.

</details>
