---
name: lm-dpo-loss
title: "DPO: the model is its own reward model"
tags: [preferences, dpo, llm, loss]
difficulty: Advanced
---

## Statement

The long way from comparisons to a better model has two steps: train a [reward model](lm-reward-model-loss), then train the language model to please it. DPO finds that the first step is not needed. A model that is trained for a reward and held on a leash gives the reward away: it is written in how much more likely an answer has become than it was at the start.

$$r(y) = \beta \left(\log \pi(y) - \log \pi_{\text{ref}}(y)\right)$$

$\pi$ is the model that learns, the policy, and $\pi_{\text{ref}}$ is a frozen copy from the beginning, the reference. All inputs are the [log-probabilities of whole answers](rl-alignment-preference-datasets-chosen-rejected), arrays `(N,)`.

- `dpo_implicit_reward(pi_logp, ref_logp, beta)` returns this reward for each answer, `(N,)`.
- `dpo_loss(pi_chosen, pi_rejected, ref_chosen, ref_rejected, beta)` puts the rewards of both answers into the loss of a reward model, the mean of $-\log \sigma(r_c - r_r)$, and returns a `float`.
- `dpo_gradients(pi_chosen, pi_rejected, ref_chosen, ref_rejected, beta)` returns the gradients of the loss with respect to `pi_chosen` and `pi_rejected`, `(N,)` each.

`reward_model_loss(r_chosen, r_rejected)` and `reward_gradients(r_chosen, r_rejected)` are there for you.

### Example

At the start the policy is the reference, all rewards are 0, and the loss is $\log 2$. It says nothing that the rejected answer is a lot more likely from the start: what counts is the change.

```python
ref_c, ref_r = np.array([-30.0]), np.array([-12.0])
print(round(dpo_loss(ref_c, ref_r, ref_c, ref_r, beta=0.1), 3))
grad_c, grad_r = dpo_gradients(ref_c, ref_r, ref_c, ref_r, beta=0.1)
print(grad_c, grad_r)
pi_c, pi_r = ref_c + 8, ref_r - 2
print(dpo_implicit_reward(pi_c, ref_c, beta=0.1))
print(dpo_implicit_reward(pi_r, ref_r, beta=0.1))
print(round(dpo_loss(pi_c, pi_r, ref_c, ref_r, beta=0.1), 3))
```

```text output
0.693
[-0.05] [0.05]
[0.8]
[-0.2]
0.313
```

### Rules

- The reference is frozen. There is no gradient for it.
- Differences can be in the thousands without an overflow.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: the rewards first</summary>

Each of the two answers has a log-probability from both models. Which two belong together in one reward?

</details>

<details>
<summary>Hint 2: nothing new to derive</summary>

You have a loss for two rewards, and its gradients with respect to them. What do the rewards of DPO have to be put into?

</details>

<details>
<summary>Hint 3: one more link of the chain</summary>

You know how the loss changes with the reward. How does the reward change with `pi_logp`?

</details>

## Theory

### Where the reward comes from

Take a model that is trained to get as much reward as possible, with a penalty $\beta \cdot \text{KL}(\pi \,\|\, \pi_{\text{ref}})$ for leaving its reference. The best such model is known in closed form:

$$\pi^*(y) = \frac{1}{Z}\; \pi_{\text{ref}}(y)\; e^{r(y) / \beta}$$

$Z$ makes the probabilities add up to 1. Solve for the reward:

$$r(y) = \beta \log \frac{\pi^*(y)}{\pi_{\text{ref}}(y)} + \beta \log Z$$

Nobody can compute $Z$, a sum over all possible answers. But it is the same for both answers to a question, and the loss only needs the difference of their rewards. There it cancels. So every policy can be read as a reward model, and trained like one.

## Explanation

The code consists of two steps that you had before: the reward, and the loss for a pair of rewards. The gradient of the second one is multiplied with $\beta$, the derivative of the reward.

$\beta$ says how short the leash is. With a large one, a small change of the log-probability is a large reward already, and the loss is soon content. With a small one, the policy has to move far. Usual values are around 0.1.

What the loss looks at is only the difference. It can fall while both answers become less likely, as long as the rejected one falls faster. In practice this happens often, so it is worth watching both rewards while training and not only the loss.

Compared with the long way, two of four models fall away. There, the reward model and a model that estimates the future reward have to be in memory too, and new answers must be written all the time. DPO learns from pairs that already exist. This is also its limit: it never sees how the present model would answer.

## Afterwards

<details>
<summary>What is the reward of an answer in DPO?</summary>

$\beta$ times how much its log-probability has grown compared with the reference.

</details>

<details>
<summary>What is the DPO loss at the first step, and why?</summary>

$\log 2$. The policy still is the reference, so both rewards are 0.

</details>

<details>
<summary>Why does the factor Z, which nobody can compute, not matter?</summary>

It is the same for both answers to the same question, and the loss needs only the difference of their rewards.

</details>
