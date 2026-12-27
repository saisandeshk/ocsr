---
name: dl-training-sgd-momentum
title: A step that remembers the last ones
tags: [deep-learning, optimizers]
difficulty: Intermediate
---

## Statement

Picture a valley that is steep from side to side and nearly flat along its floor. The gradient points at the opposite wall and hardly along the valley. [Plain steps](dl-training-sgd) jump from wall to wall and creep forward.

Momentum gives the steps a memory. For every weight it keeps a velocity $v$, and moves along that instead of the gradient:

$$v \leftarrow \beta v + g \qquad\qquad w \leftarrow w - \eta \, v$$

What points to the left once and to the right the next time cancels in $v$. What points the same way every time adds up.

Write `sgd_momentum_step(params, grads, velocities, lr, momentum=0.9)`. The three lists have the same order and the same shapes, and the velocities are 0 before the first step. It returns `(new_params, new_velocities)`, two lists of new arrays. The velocities go into the next call.

### Example

A weight whose gradient is 1 in every step. The first step is an ordinary one. Then they get longer.

```python
param, velocity = [np.array([0.0])], [np.array([0.0])]
for step in range(4):
    param, velocity = sgd_momentum_step(param, [np.array([1.0])], velocity, lr=0.1)
    print(velocity[0].round(3), param[0].round(3))
```

```text output
[1.] [-0.1]
[1.9] [-0.29]
[2.71] [-0.561]
[3.439] [-0.905]
```

### Rules

- The step uses the new velocity, in which the present gradient is contained already.
- What is passed in stays as it is.
- With `momentum=0` it is a plain step.

### Hints

<details>
<summary>Hint 1: two lines</summary>

There are two formulas, and each becomes one line. Which has to come first?

</details>

<details>
<summary>Hint 2: what carries over</summary>

The function remembers nothing between two calls. Whatever the next step needs has to be in what it returns.

</details>

## Theory

### How fast it gets

If the gradient is $g$ all the time, the velocity grows as $g,\; g + \beta g,\; g + \beta g + \beta^2 g, \dots$ and approaches

$$g \, (1 + \beta + \beta^2 + \dots) = \frac{g}{1 - \beta}$$

With $\beta = 0.9$ the steps become ten times as long as plain ones. If the gradient changes its sign every time, the same sum has alternating signs and approaches $g / (1 + \beta)$, about half a plain step. So momentum makes the steps along the valley longer and those across it shorter.

### Why not with a mean?

Some write $v \leftarrow \beta v + (1 - \beta) g$. Then $v$ is an average of the last gradients, and has their size. The steps are the same as here with a learning rate that is $1 / (1 - \beta)$ times as large. Adam uses this form. When you move a learning rate from one program to another, look which form they use.

## Explanation

For the valley $f = \tfrac{1}{2}(x^2 + 50 y^2)$ in the last test, plain steps with the best rate need more than 200 steps, and with momentum it takes fewer than 50. Nothing about the valley was told to the function. It follows from what cancels and what adds up.

The velocity belongs to the state of the training as much as the weights do. If you save only the weights, and go on from them tomorrow, the first steps start from a standstill, and the loss often jumps. That is why `optimizer.state_dict()` is saved along with the model.

Momentum also goes on when the ground rises. It can run out of a good place, and circles around the lowest point before it settles. The larger $\beta$ is, the longer that takes.

## Afterwards

<details>
<summary>A gradient is the same in every step. How much longer than plain steps do those with $\beta = 0.9$ become?</summary>

Ten times: $1 / (1 - \beta)$.

</details>

<details>
<summary>You go on with a training from saved weights, and the loss jumps up. What was not saved?</summary>

The state of the optimizer: the velocities, and for Adam the two averages and the number of the step.

</details>
