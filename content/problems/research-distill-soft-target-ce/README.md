---
name: research-distill-soft-target-ce
title: What the teacher finds possible too
tags: [distillation, classification, gradients]
difficulty: Intermediate
---

## Statement

A photo shows a dog, and the label says "dog". A large model that looks at it says more: 97 % dog, 2.9 % wolf, and next to nothing for car. That a dog looks more like a wolf than like a car is something a small model can learn from, and no label tells it. This is *distillation*: a small model, the student, learns from the answers of a large one, the teacher.

In plain probabilities, the wolf hardly counts. So both models are made less certain first. Their scores are divided by a *temperature* $T > 1$ before the softmax, and the small differences show.

For $N$ examples and $C$ classes, with the scores of the student $z$ and of the teacher $t$, both $(N, C)$, and the correct classes `labels` $(N,)$, the loss for one example is

$$L = \alpha\, T^2\, \text{KL}(p \,\|\, q) + (1 - \alpha)\, (-\ln s_y) \qquad p = \text{softmax}(t / T),\; q = \text{softmax}(z / T),\; s = \text{softmax}(z)$$

- `distillation_loss(student, teacher, labels, T, alpha)` returns the mean over the examples, as a `float`.
- `distillation_gradient(student, teacher, labels, T, alpha)` returns its derivative with respect to the scores of the student, $(N, C)$.

`log_softmax(z)` is there for you. It returns the logarithms of the softmax over the last axis.

### Example

The teacher's answer for the dog at three temperatures, and what it asks of a student that knows nothing yet. The more even the answer, the more the student hears about the wolf.

```python
teacher = np.array([[9.0, 5.5, -3.0]])
student, labels = np.zeros((1, 3)), np.array([0])
for T in (1.0, 4.0, 20.0):
    seen = np.exp(log_softmax(teacher / T))[0]
    pull = -distillation_gradient(student, teacher, labels, T, alpha=1.0)[0]
    print(f"T {T:4}  dog, wolf, car: {seen.round(3)}  pull {pull.round(2)}")
```

```text output
T  1.0  dog, wolf, car: [0.971 0.029 0.   ]  pull [ 0.64 -0.3  -0.33]
T  4.0  dog, wolf, car: [0.682 0.284 0.034]  pull [ 1.39 -0.2  -1.2 ]
T 20.0  dog, wolf, car: [0.419 0.351 0.23 ]  pull [ 1.71  0.36 -2.07]
```

### Rules

- KL is computed with the natural logarithm: the sum over all classes of $p \ln \frac{p}{q}$.
- The gradient takes the teacher as fixed.
- Scores can be 1,000 apart, and no `nan` comes out.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: stay with logarithms</summary>

$p \ln \frac{p}{q}$ is $p\,(\ln p - \ln q)$, and both logarithms come straight from `log_softmax`. Where $p$ is 0, the product is 0 as long as the logarithms are finite.

</details>

<details>
<summary>Hint 2: a gradient that you know</summary>

For a cross-entropy, the derivative with respect to the scores is "probabilities minus targets". The same holds for the soft targets $p$. What does the division by $T$ inside of the softmax add?

</details>

## Theory

### Why the factor T squared

The gradient of $\text{KL}(p \,\|\, q)$ with respect to the student's scores is $\frac{1}{T}(q - p)$. For large $T$, both distributions come close to even, and their difference is about $\frac{1}{TC}$ times the difference of the scores. So the gradient shrinks like $\frac{1}{T^2}$. The factor $T^2$ in front makes up for it. Without it, one could not change $T$ without also changing how much the labels count.

What is left for very large $T$ is remarkable:

$$T^2 \cdot \frac1T (q - p) \;\longrightarrow\; \frac{1}{C}\left(z - t\right)$$

if both rows of scores have the mean 0. The student then learns to copy the teacher's *scores*, all of them equally, also those of the classes that nobody takes seriously. A small $T$ copies only what is at the top. Values from 2 to 5 are common.

## Explanation

The labels stay in the loss because the teacher is sometimes wrong. With $\alpha = 0.9$, the student mostly listens to the teacher, and the truth corrects it.

For language models, this is done at every position of a text, with the whole vocabulary as classes. It needs the scores of the teacher, and so a teacher that runs beside the student. If one can only read what the teacher *writes*, the student learns from its texts as from any others. That is also distillation, with a single sample in place of the whole distribution.

In PyTorch it is `F.kl_div(F.log_softmax(z / T, -1), F.log_softmax(t / T, -1), log_target=True, reduction="batchmean") * T * T`. Why the arguments stand in this order is a [story of its own](rl-alignment-kl-divergence-distillation-rlhf-penalty).

## Afterwards

<details>
<summary>What can a student learn from a teacher's answer that is not in the label?</summary>

How similar the classes are: which wrong answers the teacher finds possible, and which not at all.

</details>

<details>
<summary>What does the temperature do in distillation, and why is the loss multiplied by its square?</summary>

It makes both distributions more even, so that small probabilities count. The gradient shrinks with $1/T^2$ by that, and the factor makes up for it.

</details>
