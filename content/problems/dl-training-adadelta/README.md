---
name: dl-training-adadelta
title: The learning rate that hides in epsilon (Adadelta)
tags: [optimization, adaptive-methods, training]
difficulty: Intermediate
---

## Statement

Which learning rate? *Adadelta* promises that nobody has to ask any more. It takes the length of the next step from the steps that it has made lately, compared with the gradients that it has seen lately. For this it keeps two running means for each weight, one of the squared gradients, $s$, and one of its own squared steps, $d$:

$$s \leftarrow \rho s + (1 - \rho)\, g^2, \qquad \Delta = \frac{\sqrt{d + \epsilon}}{\sqrt{s + \epsilon}}\; g$$

$$w \leftarrow w - \text{lr} \cdot \Delta, \qquad d \leftarrow \rho d + (1 - \rho)\, \Delta^2$$

Here `lr` is 1 as a rule, so it is gone. But at the start $d = 0$, and then the numerator is $\sqrt \epsilon$. You will see who decides the speed.

Write `adadelta_step(param, grad, square_avg, acc_delta, lr, rho, eps)`. The four arrays have the same shape. `square_avg` is $s$, and `acc_delta` is $d$. It returns the triple of the new `param`, `square_avg` and `acc_delta`.

### Example

The loss is $(w - 3)^2$, and $w$ starts at 0. How far has it come after 1, 100 and 500 steps? In the last line, the loss is a thousand times as large.

```python
def run(eps, scale=1.0):
    w, s, d, track = np.zeros(1), np.zeros(1), np.zeros(1), []
    for t in range(1, 501):
        w, s, d = adadelta_step(w, scale * 2 * (w - 3), s, d, 1.0, 0.95, eps)
        if t in (1, 100, 500):
            track.append(round(w[0], 4))
    return track

for eps in (1e-8, 1e-6, 1e-4):
    print(f"epsilon {eps}:", *run(eps))
print("1000 times the loss:", *run(1e-6, 1000.0))
```

```text output
epsilon 1e-08: 0.0004 0.0493 0.283
epsilon 1e-06: 0.0045 0.463 2.0418
epsilon 0.0001: 0.0447 2.5463 3.0
1000 times the loss: 0.0045 0.463 2.0418
```

A hundred times the $\epsilon$ makes the first step ten times as long. The size of the loss makes no difference.

### Rules

- $s$ takes in the new gradient before the division. $d$ takes in the new step after it.
- $d$ is the mean of $\Delta^2$, without `lr`.
- New arrays are returned, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which value is old, which is new?</summary>

Follow the two formulas from left to right. In $\Delta$, is $d$ the mean before this step or after it? Could it be the other one at all?

</details>

<details>
<summary>Hint 2: the first step by hand</summary>

With $s = d = 0$ and $\rho = 0.95$, the new $s$ is $0.05\, g^2$. How long is $\Delta$, and does it depend on $g$?

</details>

## Theory

### A step in the right unit

Let $w$ be a length in meters, and the loss a number without a unit. Then the gradient has the unit $1/\text{m}$. A plain step $\eta g$ subtracts something in $1/\text{m}$ from meters, and only the learning rate can put this right. That is why it has to be found anew for each problem.

In $\frac{\sqrt d}{\sqrt s}\, g$, the units of $s$ and $g$ cancel, and what is left is the unit of $\sqrt d$: meters, since $d$ is made from former steps. So Adadelta needs no number that depends on the problem. This is the thought behind the method.

### What epsilon does

But a mean of former steps cannot begin by itself. With $d = 0$, the first step has the length

$$\sqrt{\epsilon} \cdot \frac{|g|}{\sqrt{(1 - \rho)\, g^2}} = \sqrt{\frac{\epsilon}{1 - \rho}}$$

For $\epsilon = 10^{-6}$ and $\rho = 0.95$ that is 0.0045, for every weight and every loss.

As long as the gradient hardly changes, $g^2 / s$ is about 1, and $d$ grows by $(1 - \rho)\,\epsilon$ in each step. After $t$ steps, the steps are about $\sqrt{\epsilon\, (1 + (1 - \rho)\, t)}$ long. Everything is in proportion to $\sqrt \epsilon$. So $\epsilon$ is a learning rate after all, and it has a unit: if you measure the same weight in millimeters, the run is far too slow.

## Explanation

The order is the whole difficulty: $s$ first, then $\Delta$ from the new $s$ and the old $d$, then $d$ from $\Delta$. Written with new names, nothing that is passed in changes.

In PyTorch, `torch.optim.Adadelta` has the default $\epsilon = 10^{-6}$ and a learning rate of 1. It can be read in many places that the $\epsilon$ of an optimizer is only there against a division by 0. Here this is wrong.

The method came out in 2012 against the weakness of [Adagrad](dl-training-adagrad), whose sum of squares only grows. RMSProp had the same running mean $s$ and kept a learning rate. [Adam](dl-training-adam-full-update) added a mean of the gradients and became the standard: one number that everybody knows how to choose has turned out to be more practical than none.

## Afterwards

<details>
<summary>From which two running means does Adadelta take the length of its step?</summary>

From that of its own squared steps and that of the squared gradients. The step is the root of their quotient, times the gradient.

</details>

<details>
<summary>Adadelta has no learning rate. What decides how fast it starts?</summary>

Epsilon. At the start there are no former steps, and the first one has the length $\sqrt{\epsilon / (1 - \rho)}$.

</details>

<details>
<summary>Why does a plain gradient step have the wrong unit?</summary>

The gradient is loss per unit of the weight, so its unit is one over that of the weight. The learning rate has to carry the missing units, and depends on the problem for this reason.

</details>
