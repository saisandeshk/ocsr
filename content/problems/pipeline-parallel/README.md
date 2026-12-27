---
name: pipeline-parallel
title: Where to cut a model into stages
tags: [distributed, pipelines, binary-search]
difficulty: Intermediate
---

## Statement

A model that is too large for one GPU can be cut between its layers. The first GPU has the first layers, passes its result to the second, and so on. Each GPU is a *stage* of a pipeline. Once every stage has work, the pipeline moves at the pace of the slowest one, and all others wait for it. So the cuts should be made such that the slowest stage is as fast as possible.

Layers are not all alike: the first one looks up embeddings, some have experts, and the last one computes scores for the whole vocabulary.

Write `split_layers(costs, stages)`. `costs` is a list with the time of each layer, in the order of the model. Return a list with the number of layers in each stage, from the first stage to the last, for which the largest sum of costs in a stage is as small as possible.

### Example

Nine layers on three stages. With three layers each, the stages cost 3, 11 and 8, and two of them wait for the one in the middle. With the right cuts, no stage costs more than 8.

```python
costs = [1, 1, 1, 2, 2, 7, 3, 3, 2]
print(split_layers(costs, 3))
print([sum(costs[:5]), sum(costs[5:6]), sum(costs[6:])])
```

```text output
[5, 1, 3]
[7, 7, 8]
```

### Rules

- Layers stay in their order, and each belongs to exactly one stage. Every stage gets at least one layer, and there are at least as many layers as stages.
- Costs are whole numbers and at least 1.
- Often several ways are equally good. Any of them is right.
- There can be a few thousand layers, so trying all ways to cut takes too long.

### Hints

<details>
<summary>Hint 1: turn the question around</summary>

Suppose someone says: no stage may cost more than 8. Can you find out quickly whether three stages are enough? Go from the left, and put as much into each stage as is allowed.

</details>

<details>
<summary>Hint 2: which limits are worth a try?</summary>

If a limit works, every larger one works too. The best one lies between the largest single layer and the sum of all.

</details>

<details>
<summary>Hint 3: no stage may be empty</summary>

If the limit is generous, the first stages take everything. How many layers does a stage have to leave for those after it?

</details>

## Theory

### Why filling from the left is right

For a given limit, let the first stage take as many layers as it may. Any other valid way to cut gives the first stage at most as many, so it leaves at least as much for the others. So if any way works, this one does. The same holds for the second stage with what is left, and so on.

### Searching for the limit

The answer to "does this limit work?" is no for all small limits and yes from some point on. With [binary search](sheet-lower-bound), one finds this point in about $\log_2(\text{sum})$ questions, and each takes one walk over the layers.

It is the same question as [how large a ship has to be](sheet-ship-within-days) that carries packages in a fixed order within some days.

## Explanation

The largest layer is a lower bound that no cutting gets below. If one layer costs as much as a quarter of the model, more than four stages bring little. Then this layer has to be split itself, across several GPUs that [compute parts of the same product](research-megatron-column-shard).

In a real plan, time is not the only thing. Each stage has to fit into the memory of its GPU, and what is sent from one stage to the next should be small. Between two blocks of a Transformer, it is one row of numbers for each token, while a cut in the middle of a block would send several times as much.

## Afterwards

<details>
<summary>Which stage decides how fast a pipeline is?</summary>

The slowest one. All others have to wait for it in every step.

</details>

<details>
<summary>You search for the smallest limit with which a job can be done, and you can check any given limit quickly. How do you find it?</summary>

With binary search over the limits. If one works, all larger ones do.

</details>
