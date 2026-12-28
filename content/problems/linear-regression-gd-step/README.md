---
name: linear-regression-gd-step
title: One step down
tags: [machine-learning, linear-regression, gradient-descent]
difficulty: Beginner
---

## Statement

The [gradient](linear-regression-mse-gradient) points to where the loss grows fastest. *Gradient descent* goes the other way, by a small step, and asks again. The learning rate $\eta$ says how long the step is:

$$w \leftarrow w - \eta \frac{\partial L}{\partial w}$$

Write `gd_step(weight, bias, grad_weight, grad_bias, lr)`. It returns the pair of the new weights and the new bias.

The arithmetic takes one line. What is worth your time here is what the learning rate does. Run the example, change its numbers, and find the largest one that still works.

### Example

The loss $w^2$ has its lowest point at 0, and its derivative is $2w$. Five steps from 1, with four learning rates: slow, fast, back and forth, and away.

```python
for lr in (0.1, 0.4, 0.9, 1.1):
    w = np.array([1.0])
    path = []
    for _ in range(5):
        w, _ = gd_step(w, None, 2 * w, None, lr)
        path.append(round(float(w[0]), 3))
    print(lr, path)
```

```text output
0.1 [0.8, 0.64, 0.512, 0.41, 0.328]
0.4 [0.2, 0.04, 0.008, 0.002, 0.0]
0.9 [-0.8, 0.64, -0.512, 0.41, -0.328]
1.1 [-1.2, 1.44, -1.728, 2.074, -2.488]
```

### Rules

- `weight` and `grad_weight` have the same shape, which can be any. A model without a bias has `None` for `bias` and `grad_bias`, and gets `None` back.
- Return new arrays. The old weights stay as they are, so that one can go back to them.

### Hints

<details>
<summary>Hint 1: in place or new</summary>

`weight -= lr * grad_weight` changes the array of the caller. `weight - lr * grad_weight` makes a new one.

</details>

## Theory

### Why a step can be too long

Near its lowest point, a smooth loss looks like a parabola. Take $L = \frac{c}{2} w^2$ with the curvature $c$. Its derivative is $c w$, and one step gives

$$w - \eta c w = (1 - \eta c)\, w$$

So each step multiplies the distance from the lowest point by $1 - \eta c$. In the example $c$ is 2. With $\eta = 0.1$ the factor is 0.8, and the distance shrinks slowly. With 0.4 it is 0.2. With 0.9 it is $-0.8$: every step jumps over to the other side, and still comes closer. With 1.1 it is $-1.2$, and each jump leads farther away.

The limit is $\eta = \frac{2}{c}$. Beyond it, gradient descent explodes, no matter how good the start was.

### With many weights

Each direction has its own curvature. The steepest one decides how large $\eta$ may be, and the flattest one then takes very many steps. This is why features are brought to the same scale before training: it makes the curvatures alike.

## Explanation

A loss that grows from step to step, and soon becomes `inf` or `nan`, is the sign of a learning rate beyond the limit. One that falls, but hardly, has one that is far below it. Try numbers that are three times larger or smaller, not a little.

In PyTorch, `torch.optim.SGD` does this step for all parameters of a model. It changes them in place, to save memory, and needs `optimizer.zero_grad()` in each round, since PyTorch adds new gradients to the old ones.

## Afterwards

<details>
<summary>The loss gets larger with each step of gradient descent and ends in nan. What do you change first?</summary>

The learning rate, and make it clearly smaller. The steps jump over the lowest point and land farther away each time.

</details>

<details>
<summary>For the loss $\frac{c}{2} w^2$, up to which learning rate does gradient descent work?</summary>

Up to $2 / c$. Each step multiplies the distance by $1 - \eta c$, and this must lie between $-1$ and 1.

</details>

<details>
<summary>Why does it help gradient descent to bring all features to the same scale?</summary>

The loss is then about equally curved in all directions, and one learning rate suits them all. Otherwise the steepest direction sets the limit, and the flat ones crawl.

</details>
