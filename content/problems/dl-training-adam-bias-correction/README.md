---
name: dl-training-adam-bias-correction
title: An average that starts at 0
tags: [deep-learning, optimizers]
difficulty: Intermediate
---

## Statement

Adam looks at two things for every weight: where its gradient has been pointing lately, and how large it has been. For both it keeps a running average, so that nothing old has to be stored:

$$m \leftarrow \beta_1 m + (1 - \beta_1)\, g \qquad\qquad v \leftarrow \beta_2 v + (1 - \beta_2)\, g^2$$

Both start at 0, and that is a problem. After the first step, $m$ is a tenth of the gradient and $v$ a thousandth of its square. That is not what the gradient was like, it is what is left of the 0. The remedy is to divide by the part of the average that real gradients have contributed so far:

$$\hat m = \frac{m}{1 - \beta^t}$$

where $t$ is the number of the step, 1 for the first.

- `update_moments(m, v, grad, beta1=0.9, beta2=0.999)` returns `(m, v)` after one more gradient.
- `bias_correct(moment, beta, t)` returns the average without the influence of the 0.

Both work for numbers and for arrays.

### Example

A gradient that is always 4. The average needs a long time to get there. Corrected, it is right from the first step on.

```python
m, v = 0.0, 0.0
for t in range(1, 4):
    m, v = update_moments(m, v, 4.0)
    right_m, right_v = bias_correct(m, 0.9, t), bias_correct(v, 0.999, t)
    print(t, round(m, 3), round(right_m, 3), round(v, 3), round(right_v, 3))
```

```text output
1 0.4 4.0 0.016 16.0
2 0.76 4.0 0.032 16.0
3 1.084 4.0 0.048 16.0
```

### Rules

- $v$ is an average of squares. It is never negative, whatever the gradients are.
- The averages that you go on with are the uncorrected ones. The correction is for reading them only.
- Arrays that are passed in stay as they are.

### Hints

<details>
<summary>Hint 1: how much weight is there?</summary>

After two steps, $m = 0.9 \cdot 0.1\, g_1 + 0.1\, g_2$. Add up the two factors. What would they have to add up to, for an average?

</details>

<details>
<summary>Hint 2: after $t$ steps</summary>

The first $m$, the 0, has been multiplied by $\beta$ in each step. How much of it is left after $t$ steps? The rest is the weight of all gradients together.

</details>

## Theory

### Where $1 - \beta^t$ comes from

Write the average out:

$$m_t = (1 - \beta) \left( g_t + \beta g_{t-1} + \beta^2 g_{t-2} + \dots + \beta^{t-1} g_1 \right)$$

The factors add up to $(1 - \beta)(1 + \beta + \dots + \beta^{t-1}) = 1 - \beta^t$, by the formula for a geometric series. For a true average they should add up to 1. Dividing by $1 - \beta^t$ makes them do so.

How long it matters depends on $\beta$. For $\beta_1 = 0.9$ the factor is 0.65 after ten steps, and it hardly matters any more after thirty. For $\beta_2 = 0.999$ it is 0.01 after ten steps and 0.63 after a thousand.

## Explanation

Both functions are one formula each. What goes wrong is where the result goes: if you put $\hat m$ back into $m$, it is corrected again in the next step, and the averages grow without a reason.

Without the correction, the first steps of Adam would not be too short, as one might think. Adam divides by $\sqrt{v}$. After the first step $m$ is a tenth of the gradient and $\sqrt v$ about a thirtieth of it, so the step would be three times too long, at the moment when the network knows least.

You will meet such averages again. Batch normalization keeps its mean this way for the time after the training, and averaged weights in image generators do too. They usually do without a correction and begin with the first value instead of 0.

## Afterwards

<details>
<summary>What does Adam divide its averages by, and why?</summary>

By $1 - \beta^t$. The average started at 0, and after $t$ steps this is the share that real gradients have in it.

</details>

<details>
<summary>How many of the last gradients does an average with $\beta = 0.99$ more or less look back on?</summary>

About 100: $1 / (1 - \beta)$. Older ones have less than about a third of the weight of the newest.

</details>
