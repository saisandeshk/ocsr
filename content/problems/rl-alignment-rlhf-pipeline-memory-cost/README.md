---
name: rl-alignment-rlhf-pipeline-memory-cost
title: Four models in one training
tags: [alignment, memory, counting]
difficulty: Beginner
---

## Statement

Training with rewards takes more than one model. In PPO, the *policy* learns to answer, a *value model* learns to predict the reward, a *reward model* judges the answers, and a frozen *reference* watches that the policy does not run away. Four large models at the same time. That is why many people use methods that need fewer of them.

A plan is a list of models. Each is a dict:

- `{"weights": n, "trained": True}`: a model that learns. It takes 16 bytes for each weight: the weight itself, its gradient, and what the optimizer remembers.
- `{"weights": n, "trained": False}`: a frozen one, with 2 bytes for each weight.
- `{"on": i, "adapter": m}`: no model of its own, but [thin matrices](rl-alignment-lora-low-rank-adapters) with $m$ numbers in all, on the frozen model at the place $i$ of the list. They are trained, with 16 bytes for each. The model below them is counted once, however many adapters it carries.

Write

- `memory(plan)`: the bytes that all models of a plan need together.
- `without(plan, i)`: the bytes that are left if the model at place $i$ is *not* needed during the training, because its answers have been computed beforehand and stored. If an adapter stands on this model, raise a `ValueError`.
- `cheapest(plans)`: the name of the plan with the least memory, from a dict of name to plan. Among equals, the first.

### Example

Ways to train a model with 7 billion weights. In the second plan, policy and value model are adapters on the same frozen model, which is also the reference.

```python
own = {"weights": 7e9, "trained": True}
frozen = {"weights": 7e9, "trained": False}
thin = {"on": 0, "adapter": 2e7}
plans = {
    "PPO": [own, own, frozen, frozen],
    "PPO, adapters": [frozen, thin, thin, frozen],
    "DPO": [own, frozen],
}
for name, plan in plans.items():
    print(f"{name:14} {memory(plan) / 1e9:6.1f} GB")
print(f"DPO, reference stored: {without(plans['DPO'], 1) / 1e9:.0f} GB")
print(cheapest(plans))
```

```text output
PPO             252.0 GB
PPO, adapters    28.6 GB
DPO             126.0 GB
DPO, reference stored: 112 GB
PPO, adapters
```

### Rules

- The place `on` always points to a model with weights of its own that is not trained. It may stand before or after the adapter.
- A plan has at least one entry, and `plans` has at least one plan. Nothing is changed.

### Hints

<details>
<summary>Hint 1: one function for one model</summary>

How many bytes does a single dict of the list stand for? With this answered, the rest is a sum.

</details>

<details>
<summary>Hint 2: who stands on it</summary>

Before a model is taken out, look through the plan for an entry whose `"on"` is this place.

</details>

## Theory

### Who needs what

| method | trained | frozen |
| --- | --- | --- |
| fine-tuning on examples | the model | |
| PPO | policy, value model | reward model, reference |
| [GRPO](lm-group-relative-advantages) | policy | reward model or a program that checks, reference |
| [DPO](lm-dpo-loss) | policy | reference |

A trained model takes eight times as much as a frozen one. So the first question is always: which models really have to learn? GRPO got rid of the value model, by comparing answers with each other. Where a program can check the answer, the reward model goes as well.

### What need not be there all the time

The reference in DPO gives one number for each answer in the data, and this number never changes. So it is computed once, before the training, and stored. In PPO that is not possible: the answers are new in every round.

## Explanation

With adapters, turning them off gives the frozen model. So the reference costs nothing extra: it is the model below, asked without the adapter. This is the trick that makes such trainings possible on a single card.

The calculation leaves out what a [batch](lm-training-memory-accounting) needs and the cache while the answers are being written. In PPO, writing the answers takes most of the time. Large installations use separate cards for it and send the new weights over after each round.

## Afterwards

<details>
<summary>Which four models does PPO for language models need, and which of them learn?</summary>

The policy and the value model learn. The reward model and the reference are frozen.

</details>

<details>
<summary>Why does DPO need so much less memory than PPO?</summary>

It has no reward model and no value model. And the numbers of the reference can be computed before the training, since the answers do not change.

</details>
