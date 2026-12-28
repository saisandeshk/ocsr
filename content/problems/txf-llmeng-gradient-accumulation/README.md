---
name: txf-llmeng-gradient-accumulation
title: A large batch in small bites
tags: [training, gradients]
difficulty: Intermediate
---

## Statement

The recipe says "batches of 1,024 texts", and your card holds 64. That is no reason to give up: compute the gradient of 64 texts, keep it, compute that of the next 64, add it, and after 16 such *bites* make one step. The result is the same as with the large batch, bit for bit apart from rounding. But everything that a step does has to happen once per *step*, and not once per bite. That is where the mistakes are.

Write `train(w, bites, every, lr, limit)`. `bites` is a list of pairs: the *sum* of the gradients of the tokens in this bite, an array like `w`, and the number of tokens. The bites have different numbers of tokens. For each group of `every` bites, in order:

1. The gradient of the step is the mean over all tokens of the group.
2. If its length is above `limit`, scale it down to the length `limit`.
3. Make a step: $w \leftarrow w - \text{lr} \cdot g$.

If fewer than `every` bites are left at the end, they make a last, smaller group. Return the pair of the weights and the number of steps.

### Example

One step with the whole batch, and the same batch in four bites.

```python
rng = np.random.default_rng(0)
grads = rng.normal(1, 1, size=(100, 3))
whole = [(grads.sum(axis=0), 100)]
bites = [(part.sum(axis=0), len(part)) for part in np.split(grads, [40, 45, 80])]
for group, every in ((whole, 1), (bites, 4), (bites, 1)):
    w, steps = train(np.zeros(3), group, every, lr=0.1, limit=1.0)
    print(steps, w.round(4))
```

```text output
1 [-0.0537 -0.06   -0.0593]
1 [-0.0537 -0.06   -0.0593]
4 [-0.1982 -0.2603 -0.2144]
```

The last line is what comes out if one forgets the bites and makes a step after each.

### Rules

- `w` and the arrays in `bites` are not changed.
- `every` is at least 1. Without any bites, the weights come back as a copy, with 0 steps.
- A bite can have 0 tokens, but not a whole group.

### Hints

<details>
<summary>Hint 1: a group at a time</summary>

`range(0, len(bites), every)` gives the beginning of each group, also of the last, shorter one.

</details>

<details>
<summary>Hint 2: when to divide, when to clip</summary>

Add up sums and counts first. What would go wrong if you clipped each bite by itself?

</details>

## Theory

### What has to be counted in steps

With `every = 16`, there are 16 bites for each step. These things belong to the step:

- *the mean:* one division by all tokens of the group. A [mean of means](systems-distributed-data-parallelism-gradient-averaging) is wrong if the bites have different numbers of tokens.
- *the limit for the length.* A single bite is noisier, so its gradient is longer. Clipping each bite would shorten nearly all of them, and the sum would point somewhere else.
- *the learning rate.* A schedule with 10,000 steps that is moved on after each bite is over after 625 steps.
- *the optimizer.* Its running means are updated once.

### What it cannot do

Two things are different from a true large batch. [Batch norm](dl-training-batchnorm) sees only 64 examples at a time. And a loss that compares the examples of a batch with each other, as for [images and captions](vision-vit-info-nce), cannot be cut into bites, because each example needs all the others.

## Explanation

The time per step is 16 times that of a bite. One gains memory and pays with time. The number of tokens per second stays the same.

In PyTorch, `loss.backward()` *adds* to the gradients that are there. So accumulating is the default, and `optimizer.zero_grad()` is what one must not forget at the right moment. The loss of each bite is divided by the number of tokens of the whole group before `backward()`. This number has to be known before the first bite.

In 2024, many popular libraries were found to take the mean of the bites' means, in language models with texts of different lengths. The training worked and was a bit worse, for years.

## Afterwards

<details>
<summary>You accumulate the gradients of 16 bites. What happens once per bite, and what once per step?</summary>

Per bite: forward, backward, and adding up. Per step: dividing by all tokens, limiting the length, the step of the optimizer, and moving on the schedule.

</details>

<details>
<summary>Why must one not clip the gradient of each bite by itself?</summary>

A small bite has a longer, noisier gradient, so nearly every one would be shortened, by different factors. Their sum then no longer points in the direction of the whole batch.

</details>
