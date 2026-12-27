---
name: rl-alignment-kl-divergence-distillation-rlhf-penalty
title: "KL divergence has a direction"
tags: [fine-tuning, distillation, rlhf, information-theory]
difficulty: Intermediate
---

## Statement

Two models look at the same text, and each gives a probability to every word. How far apart are they? The KL divergence answers that with a number, but it is no distance: from P to Q is something else than from Q to P. Two parts of training use it in opposite directions.

$$\text{KL}(p \,\|\, q) = \sum_j p_j \log \frac{p_j}{q_j}$$

- **Distillation.** A small model, the student, learns from a large one, the teacher. `distillation_loss(teacher_probs, student_probs)` is KL(teacher ‖ student), as the mean over all rows.
- **A leash.** In training with rewards, a model must not run away from the one it started as. `rlhf_kl_penalty(policy_probs, reference_probs, beta)` is KL(policy ‖ reference), as the mean over all rows, times `beta`. The policy is the model that learns.

All arrays have the shape `(N, V)`: one row for each place in the text, one column for each word, and every row adds up to 1. Both functions return a `float`, computed with the natural logarithm.

### Example

The first model finds two words likely. A narrow one bets on the first of them, and a wide one gives all three the same. As students, the wide one is better, because it misses neither word. As a policy on a leash, the narrow one is closer: it never says what the reference finds unlikely.

```python
two = np.array([[0.495, 0.01, 0.495]])
narrow = np.array([[0.98, 0.01, 0.01]])
wide = np.full((1, 3), 1 / 3)
for q in (narrow, wide):
    loss, penalty = distillation_loss(two, q), rlhf_kl_penalty(q, two, 1.0)
    print(round(loss, 2), round(penalty, 2))
```

```text output
1.59 0.63
0.36 0.91
```

### Rules

- Where $p_j = 0$, the word adds 0, also if $q_j$ is 0 as well.
- Where $p_j > 0$ and $q_j = 0$, the result is `inf`. That is right and no error.
- There is no warning in either case, and no small number is added to the probabilities.
- No loop over the rows.

### Hints

<details>
<summary>Hint 1: who weights</summary>

In both functions, one model weights the logarithms and the other stands below the line. Which one is $p$ in each case?

</details>

<details>
<summary>Hint 2: sum here, mean there</summary>

The formula is for one row. Over which axis is a sum taken, and over which a mean?

</details>

<details>
<summary>Hint 3: the empty words</summary>

`np.where` can choose 0 where $p$ is 0. It still computes the logarithm everywhere. `np.errstate` can keep NumPy quiet about it.

</details>

## Theory

### What each direction punishes

The first model decides which words count, since it is the weight. In KL(teacher ‖ student), a word that the teacher likes and the student finds impossible costs a lot. What the student says beyond that costs little. So the student spreads out until it covers everything the teacher does.

In KL(policy ‖ reference), only what the policy says itself has a weight. If it says something that the reference finds impossible, that costs a lot. If it leaves out half of what the reference would say, it costs $\log 2$ at most. So the policy may become narrow, but not strange.

## Explanation

One small function does the work for both, and what differs is the order of its arguments. The computation runs over all rows at once: the sum over the words, and the mean over the places.

A small number inside of the logarithm is a common habit, and it makes the result finite where it should be infinite. It also changes every other value a little. In real programs the question does not come up, because they work with the logarithms of the probabilities, straight from the scores, and these are never exactly 0.

PyTorch's `F.kl_div(input, target)` has a trap of its own: it computes KL(target ‖ input), so the arguments stand the other way round than on paper, and the first one has to be a logarithm. With `reduction="mean"` it also divides by the number of all elements and not by the rows. What you want is `"batchmean"`.

## Afterwards

<details>
<summary>Which of the two models is the weight in distillation, and which in the penalty of RLHF?</summary>

In distillation the teacher, in the penalty the policy. The first argument of KL is the weight.

</details>

<details>
<summary>A student finds a word impossible that the teacher uses often. What does the distillation loss say, and what if it is the other way round?</summary>

It gets very large, or infinite. The other way round it costs little, because the teacher gives this word no weight.

</details>
