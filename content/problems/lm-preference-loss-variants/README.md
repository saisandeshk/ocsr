---
name: lm-preference-loss-variants
title: "Two repairs of DPO: IPO and SimPO"
tags: [preferences, dpo, llm, loss]
difficulty: Intermediate
---

## Statement

[DPO](lm-dpo-loss) has two weak points. It is never content: however far apart the two answers are, a little further makes the loss a little smaller, and so a model learns even random votes by heart. And it compares sums over words, in which a long answer counts differently than a short one. Each of these losses repairs one of the two.

**IPO** names a distance that is enough. With $h$ as the change of the chosen answer minus the change of the rejected one, it asks for exactly $1 / (2\tau)$:

$$h = \left(\log \pi_c - \log \pi_{\text{ref},c}\right) - \left(\log \pi_r - \log \pi_{\text{ref},r}\right) \qquad L = \left(h - \frac{1}{2\tau}\right)^2$$

**SimPO** takes the mean per word instead of the sum, and does without the reference. In its place comes a margin $\gamma$ by which the chosen answer has to win:

$$z = \beta \left(\frac{\log \pi_c}{\ell_c} - \frac{\log \pi_r}{\ell_r}\right) - \gamma \qquad L = -\log \sigma(z)$$

- `ipo_loss(pi_chosen, pi_rejected, ref_chosen, ref_rejected, tau)`
- `simpo_loss(pi_chosen, pi_rejected, len_chosen, len_rejected, beta, gamma)`

All arrays are `(N,)`: log-probabilities of whole answers, and the numbers of their words $\ell$. Both functions return the mean over the pairs, as a `float`.

### Example

First IPO with $\tau = 0.1$, which asks for a distance of 5. Below and above it the loss grows. Then two answers of 10 and 40 words, in which the model finds every single word equally likely. For SimPO they are equal, although the sums differ by 30.

```python
zero = np.zeros(1)
for h in (0.0, 5.0, 20.0):
    print(h, ipo_loss(np.array([h]), zero, zero, zero, tau=0.1))
print(round(simpo_loss(np.array([-10.0]), np.array([-40.0]),
                       np.array([10]), np.array([40]), 5.0, 0.0), 3))
```

```text output
0.0 25.0
5.0 0.0
20.0 225.0
0.693
```

### Rules

- IPO has no logarithm and no sigmoid. Its distance $h$ is not multiplied by anything.
- In SimPO, the margin is subtracted after the multiplication with `beta`.
- Differences can be in the thousands without an overflow.

### Hints

<details>
<summary>Hint 1: two differences in one</summary>

For IPO each answer has a change, policy minus reference. Which of the two changes is subtracted from which?

</details>

<details>
<summary>Hint 2: a loss without an end, and one with</summary>

Which value of $h$ makes the squared loss 0? What is the largest value that $-\log\sigma$ would like?

</details>

<details>
<summary>Hint 3: the logarithm that you know</summary>

$-\log \sigma(z)$ is $\log(1 + e^{-z})$. NumPy has a function for it that does not overflow.

</details>

## Theory

### Why a target helps against noise

Suppose that 70% of people prefer the first answer. A model with the loss of DPO should then stop at the odds of 7 to 3. But a data set often holds each pair only once, with a single vote. For this one vote, the best distance is infinite, and a large model can reach it by learning the pair by heart.

With the squared loss, the best distance for a single vote is $1/(2\tau)$, a finite number. If votes contradict each other, the minimum lies at their mean: with 70% on one side it is $0.4 / (2\tau)$. So $\tau$ plays the part of the leash.

## Explanation

Both losses are one line after the distance has been computed. What makes them different from DPO is what they do for large distances: the gradient of $-\log\sigma$ gets small but never 0, and that of the square changes its sign.

In SimPO, dividing by the length changes the question from "which answer is more likely" to "which one does the model find more natural, word for word". Sums make long answers look worse, always, and a model can exploit that by changing the length. The margin takes over the task of the reference: without it, equal scores would nearly be enough. That the reference is gone saves memory, since only one model has to be loaded.

There are more members of this family, such as KTO, which needs no pairs. The library `trl` has several of them, some under the option `loss_type` of its DPO trainer.

## Afterwards

<details>
<summary>What does IPO change compared with DPO?</summary>

It asks for a fixed distance between the answers, with a squared error. DPO always wants more, and so it learns single votes by heart.

</details>

<details>
<summary>What does SimPO leave out, and by what is it replaced?</summary>

The reference model. A margin takes its place, and the log-probabilities are divided by the length of the answers.

</details>
