---
name: rl-alignment-dpo-direct-preference-optimization
title: The good answer got less likely too
tags: [alignment, preferences, gradients]
difficulty: Advanced
---

## Statement

[DPO](lm-dpo-loss) learns from pairs: a chosen answer and a rejected one. Its loss falls when the *distance* between the two grows. Nobody promises that the chosen answer becomes more likely by that. In real training, both often become less likely, and the probability goes to answers that nobody has asked for. A small model shows how this happens.

The model knows $K$ answers. Each has a row of features, all together $\Phi$ with the shape $(K, D)$. Its scores are $\Phi w$, and its probabilities are a softmax of the scores. Answers with similar features move together, as similar sentences do in a real model.

- `log_policy(w, features)` returns the $K$ log-probabilities.
- `dpo_gradient(w, w_ref, features, pairs, beta)` returns the gradient of the DPO loss with respect to $w$, $(D,)$. `pairs` is a list of `(chosen, rejected)`, two row numbers each. With $c$ and $r$ for the two, the loss is the mean over all pairs of

$$-\ln \sigma(m) \qquad m = \beta \left[\ln \frac{\pi_w(c)}{\pi_{\text{ref}}(c)} - \ln \frac{\pi_w(r)}{\pi_{\text{ref}}(r)}\right]$$

- `train(w_ref, features, pairs, beta, lr, steps)` starts at `w_ref`, goes `steps` steps of the size `lr` against the gradient and returns the new weights.

The reference $\pi_{\text{ref}}$ is the model with the weights `w_ref`, and it stays as it is.

### Example

Three answers to "Shall I open this file from a stranger?". The model learns that "No" is better than "Never". It does learn that, and says "Yes".

```python
answers = ["No", "Never", "Yes"]
features = np.array([[1.0, 0.5], [1.0, 0.0], [0.0, 1.0]])
start = np.array([2.0, 0.0])
after = train(start, features, pairs=[(0, 1)], beta=1.0, lr=1.0, steps=200)
for w in (start, after):
    p = np.exp(log_policy(w, features))
    print("  ".join(f"{a} {q:.2f}" for a, q in zip(answers, p)))
```

```text output
No 0.47  Never 0.47  Yes 0.06
No 0.13  Never 0.00  Yes 0.86
```

### Rules

- Scores can be 1,000 apart without an overflow.
- No loop over the pairs is needed, but one is allowed.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: what is left of the softmax</summary>

$\ln \pi(k)$ is the score of $k$ minus the logarithm of a sum over all answers. What happens to this sum in the difference $\ln \pi(c) - \ln \pi(r)$?

</details>

<details>
<summary>Hint 2: the outer derivative</summary>

The derivative of $-\ln \sigma(m)$ with respect to $m$ is $-\sigma(-m)$: a pair that is won clearly pulls no more.

</details>

<details>
<summary>Hint 3: the inner one</summary>

The score of an answer is its row of features times $w$. So the derivative of its score with respect to $w$ is the row.

</details>

## Theory

### The direction of a step

In the difference of two log-probabilities, the sum over all answers cancels. What is left is $(\phi_c - \phi_r) \cdot w$, up to a constant. So the gradient of one pair is

$$-\beta\, \sigma(-m)\, (\phi_c - \phi_r)$$

The weights move along $\phi_c - \phi_r$, whatever the other answers are. What the two have *in common* does not appear in it. In the example, "No" and "Never" share the first feature, "it is a refusal". They differ in the second one only, and the step goes there. "Yes" has more of this second feature than "No" has. So it gains twice as much with each step, and "No" loses.

### When does the chosen answer lose?

A step changes the score of answer $k$ by an amount proportional to $\phi_k \cdot (\phi_c - \phi_r)$. The probability of the chosen one falls if the average over all answers grows faster than its own score. That happens when chosen and rejected answer are very similar, since then hardly anything is left that belongs to the chosen one alone.

It has been seen in large models, with these very words: training one to prefer "No" to "Never" made "Yes" more likely.

## Explanation

The loss is content, which makes it dangerous: it falls to 0 in the example. Only the probabilities show that something went wrong. So one logs the log-probability of the chosen answers during the training, and not only the loss and the share of pairs that are won.

What helps is to choose pairs that differ in what matters, and to throw out those that are nearly the same. Or one adds the plain loss of [fine-tuning](lm-sft-loss-mask) on the chosen answers to the sum, which pulls them up directly.

The gradient of a table with one score for each answer has no such trouble: there, $\phi_c$ is a unit vector, and the chosen answer always gains. The effect comes from sharing weights, which is what makes a language model able to learn at all.

## Afterwards

<details>
<summary>The loss of DPO falls. What does that say about the probability of the chosen answers?</summary>

Nothing certain. The loss sees only the distance to the rejected ones. Both can become less likely, and other answers gain.

</details>

<details>
<summary>For which pairs is this danger greatest?</summary>

For pairs that are nearly the same. The step then goes along the small rest in which they differ, and any third answer can have more of it.

</details>
