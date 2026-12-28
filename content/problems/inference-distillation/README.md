---
name: inference-distillation
title: "A small model learns from the doubts of a large one"
tags: [distillation, loss, gradient]
difficulty: Advanced
---

## Statement

A label says "cat" and nothing else. A large model says: cat, but it could be a lynx, and it is certainly not a truck. This is worth more than the label, and a small model can learn from it. The large one is called teacher, the small one student.

The doubts of a good teacher are tiny, 0.001 for the lynx. So the logits of both are divided by a temperature $T$ before the softmax, which makes small probabilities larger. The loss mixes two goals, to be like the teacher and to get the label right:

$$L = \alpha\, T^2 \cdot \frac{1}{N}\sum_n \text{KL}\left(p_n^{(T)} \,\|\, q_n^{(T)}\right) \;+\; (1 - \alpha) \cdot \frac{1}{N}\sum_n -\log q_{n, y_n}$$

$p^{(T)}$ is the softmax of the logits of the teacher divided by $T$, $q^{(T)}$ the same for the student, and $q$ without a temperature is the usual softmax of the student.

- `distillation_loss(student, teacher, labels, T=2.0, alpha=0.5)` takes logits `(N, C)` of both models and the labels `(N,)`. It returns $L$ as a `float`.
- `distillation_gradient(student, teacher, labels, T=2.0, alpha=0.5)` returns the gradient of $L$ with respect to the logits of the student, `(N, C)`.

`softmax_last_axis(Z)` is there for you.

### Example

Both models are sure of class 0. The teacher finds class 1 more likely than class 2, and the student does not see this. At a temperature of 1 the soft part is hardly there, at 4 it speaks clearly.

```python
teacher = np.array([[8.0, 3.0, -2.0]])
student = np.array([[8.0, -2.0, -2.0]])
labels = np.array([0])
for T in (1.0, 4.0):
    both = student, teacher, labels, T, 1.0
    print(T, round(distillation_loss(*both), 4))
    print(distillation_gradient(*both).round(3))
```

```text output
1.0 0.0268
[[ 0.007 -0.007  0.   ]]
4.0 1.5985
[[ 0.513 -0.555  0.042]]
```

### Rules

- Logits can be in the thousands, at any temperature, without `nan` or `inf`.
- The teacher is not trained. There is no gradient for it.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: logarithms from the start</summary>

If a probability is rounded to 0, its logarithm is lost. How do you get $\log q$ from the logits without computing $q$ first?

</details>

<details>
<summary>Hint 2: a gradient that you know</summary>

$\text{KL}(p\,\|\,q)$ is a cross-entropy with the soft labels $p$, minus something that does not depend on the student. What is the gradient of a cross-entropy with respect to the logits?

</details>

<details>
<summary>Hint 3: the temperature in the chain</summary>

The softmax sees $s / T$, not $s$. Which factor does this give in the gradient? What remains of $T^2$?

</details>

## Theory

### Where the factor T² comes from

The gradient of the KL term with respect to the student's logits is $\frac{1}{T}(q^{(T)} - p^{(T)})$. For a large $T$ the softmax is nearly linear: with $C$ classes and logits whose mean is 0,

$$q_j^{(T)} \approx \frac{1}{C}\left(1 + \frac{s_j}{T}\right) \qquad\text{so}\qquad \frac{1}{T}\left(q_j^{(T)} - p_j^{(T)}\right) \approx \frac{1}{C\,T^2}(s_j - t_j)$$

Without a correction, a higher temperature would make the soft part weaker with $1/T^2$, and $\alpha$ would mean something else for each $T$. The factor $T^2$ cancels this.

The formula also says what the student learns at a high temperature: to have the same logits as the teacher, down to the unlikely classes. At $T = 1$, it only learns the large ones.

## Explanation

Everything is computed from logarithms. `log_softmax` subtracts the largest logit first, so no exponent is above 0, and a class with probability 0 still has a finite logarithm. In the KL term, $p \log p$ becomes $0 \cdot (-1000)$, which is 0 as it should be. With `np.log(softmax(x))` it would be `nan`.

The gradient needs no derivation of its own. Both parts are cross-entropies, one with soft labels and one with hard ones, and each has the gradient prediction minus label. The first is multiplied by $\alpha T^2 \cdot \frac{1}{T} = \alpha T$.

A common mistake is to use the temperature for the hard part too. The student is asked at $T = 1$ later, and that is where it has to be right.

In PyTorch, `F.kl_div(log_q, p, reduction="batchmean")` takes the logarithms of the student first, and with the default `reduction="mean"` it divides by `N * C`, which makes the soft part too small. For language models, the same is done for every word. Often the teacher also writes the training texts itself, and then only its words are needed and not its probabilities.

## Afterwards

<details>
<summary>What can a student learn from a teacher that labels do not contain?</summary>

How likely the wrong answers are. That a cat resembles a lynx more than a truck is only in the probabilities.

</details>

<details>
<summary>What does the temperature do in distillation?</summary>

It brings out the small probabilities. At a high temperature, the student learns the logits of all classes and not only of the largest.

</details>

<details>
<summary>Why is the soft part multiplied by T²?</summary>

Its gradient shrinks with 1/T². The factor keeps the weight between both parts the same for every temperature.

</details>
