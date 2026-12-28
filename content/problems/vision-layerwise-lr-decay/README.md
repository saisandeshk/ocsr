---
name: vision-layerwise-lr-decay
title: The first layers move least
tags: [transfer-learning, optimization]
difficulty: Beginner
---

## Statement

The first layers of a trained network find edges and colors. They are right for nearly every task. The last ones know about dog breeds, and that has to change for your task. The new head knows nothing at all. So it makes sense to let the layers move at different speeds: the head with the full learning rate, each block below it a bit slower, and the entrance slowest. For a network with $L$ blocks and a factor `decay` below 1,

$$\text{lr}(d) = \text{top} \cdot \text{decay}^{\,L + 1 - d}$$

Here $d$ is the depth: 0 for the entrance, $i + 1$ for block $i$ (blocks are counted from 0), and $L + 1$ for everything after the blocks.

An optimizer wants *groups* of parameters with one learning rate each. Write `lr_groups(names, top, decay)`. `names` lists the parameters of the network. Those that begin with `embed.` belong to the entrance, those that begin with `blocks.3.` to block 3, and all others come after the blocks. Return a list of pairs `(lr, names)`, one for each depth that occurs, from the entrance to the head, with the names in the order in which they were given.

### Example

```python
names = ["embed.proj", "blocks.0.w", "blocks.0.b", "blocks.1.w", "norm.w", "head.w"]
for lr, group in lr_groups(names, top=0.001, decay=0.5):
    print(f"{lr:.6f}", group)
```

```text output
0.000125 ['embed.proj']
0.000250 ['blocks.0.w', 'blocks.0.b']
0.000500 ['blocks.1.w']
0.001000 ['norm.w', 'head.w']
```

### Rules

- $L$ is found from the names: the highest block number plus 1, or 0 if there are no blocks.
- There may be more than ten blocks. Block 10 comes after block 9.
- The names may come in any order.

### Hints

<details>
<summary>Hint 1: from a name to its depth</summary>

`name.split(".")` gives the parts. The first one says to which piece it belongs, and for a block, the second one is its number, as a text.

</details>

<details>
<summary>Hint 2: collecting</summary>

A dictionary from the depth to a list of names collects the groups. Sorted by depth, it has the right order, if the depths are numbers and not texts.

</details>

## Theory

### Why not one small rate for all?

A small rate protects what the network knows, and it lets the new head learn so slowly that it takes forever. A large one trains the head and destroys the first layers in the first hundred steps, because the untrained head sends large and senseless gradients down. Different rates solve both at once.

There is a second way with the same aim: freeze the body first, train only the head, and then unfreeze everything with a small rate.

### What the factor does

With `decay = 0.75` and 12 blocks, the entrance moves with $0.75^{13} \approx 2.4\,\%$ of the top rate. A factor of 1 gives the usual training, and 0 freezes everything except what comes after the blocks. So the factor is a dial between [a frozen body](vision-freeze-by-depth) and training everything. For vision transformers, values from 0.65 to 0.9 are usual. The bigger the network, the closer to 1.

## Explanation

The regular part is the formula, and the mistakes are in the names. Sorted as texts, `blocks.10` stands before `blocks.2`. So the number has to become an `int` first.

For PyTorch, one turns the pairs into `[{"params": [...], "lr": lr}, …]`. If a schedule changes the learning rate over time, it multiplies the rate of each group, so the ratios stay.

It is worth printing the groups once before a long run. A name that nobody has thought of lands in the last group and gets the full rate.

## Afterwards

<details>
<summary>Why do the first layers get a smaller learning rate than the last ones when a network is fine-tuned?</summary>

They have learned general things, such as edges, that are right for the new task as well. The later ones are closer to the old task and have to change more.

</details>

<details>
<summary>Which two well-known cases are the ends of the dial, with the factors 1 and 0?</summary>

1 trains all layers with the same rate. 0 freezes the body and trains only the head.

</details>
