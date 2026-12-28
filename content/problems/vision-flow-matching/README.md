---
name: vision-flow-matching
beside: vision-ddim-sampling-step
title: Draw a straight line from noise to picture (flow matching)
tags: [diffusion, flow-matching, generative-models]
difficulty: Advanced
---

## Statement

[Diffusion](vision-forward-diffusion) needs a schedule, roots, and a rule for the way back. Flow matching asks for less. Take a picture $x_1$ and a piece of noise $x_0$, and draw a straight line between them. At the time $t$ between 0 and 1, one is at

$$x_t = (1 - t)\, x_0 + t\, x_1$$

and moves with the velocity $x_1 - x_0$, the same at all times. The network sees the place $x_t$ and the time $t$, and learns to say the velocity. To make a picture, start from noise and follow what the network says. Stable Diffusion 3 and Flux work like this.

- `flow_loss(predict, x0, x1, t)` returns the loss of one batch as a `float`: the mean squared error, over all numbers, between `predict(x_t, t)` and the velocity. `x0` and `x1` have the shape $(N, D)$, and `t` is $(N,)$: each row has a time of its own.
- `flow_sample(predict, x, steps)` starts at the noise `x`, $(N, D)$, at the time 0, and takes `steps` steps of the same length to the time 1:

$$x \leftarrow x + \frac{1}{\text{steps}} \cdot \text{predict}(x, t), \qquad t = 0, \tfrac{1}{\text{steps}}, \tfrac{2}{\text{steps}}, \dots$$

`best_velocity(data)` is there for you. It returns the function `predict(x, t)` with the lowest possible loss for a small training set.

### Example

Eight points on a circle with radius 2 play the pictures. The lines are straight, but one step is not enough. How far do 500 walks end from the nearest point?

```python
angle = np.arange(8) * np.pi / 4
data = 2 * np.stack([np.cos(angle), np.sin(angle)], axis=1)
predict = best_velocity(data)
rng = np.random.default_rng(0)
noise = rng.normal(size=(500, 2))
for steps in (1, 2, 5, 10):
    x = flow_sample(predict, noise, steps)
    distance = np.linalg.norm(x[:, None] - data, axis=2).min(axis=1)
    print(steps, distance.mean().round(4))
pictures = data[rng.integers(8, size=500)]
print(round(flow_loss(predict, noise, pictures, rng.random(500)), 2))
```

```text output
1 2.0
2 0.7453
5 0.0526
10 0.0001
1.63
```

After one step, every walk stands in the center of the circle, at the mean of all pictures.

### Rules

- `predict` always gets the times as an array $(N,)$, also in `flow_sample`, where all of them are equal.
- `predict` is called once for a loss, and once for each step. The last call is at the time $1 - 1/\text{steps}$, never at 1.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a time for each row</summary>

`t` has the shape $(N,)$, and `x0` has $(N, D)$. Which shape does `t` need, so that each row is mixed with its own time?

</details>

<details>
<summary>Hint 2: what is the network asked, and what is right?</summary>

It sees the point on the line. The right answer does not depend on $t$ at all: it is the way from one end to the other.

</details>

## Theory

### If the lines are straight, why does one step fail?

Each picture is joined with a random piece of noise. So the lines cross. At a crossing, one line goes to the left and one to the right, and the network, which sees only the place and the time, can give one answer. With the squared error it learns the *mean* of all velocities that pass there. At the time 0, any piece of noise can lead to any picture, so the answer is the way to the mean of all pictures. Later, fewer lines are possible, and the answers become definite.

The paths that one follows are therefore curves, although every line of the training was straight. They never cross each other: at each place and time, there is one direction.

### Why this produces the right pictures

Imagine a cloud of points in which each moves along its own straight line, and a second cloud in which each follows the *mean* velocity of its place. At every moment and in every place, as much flows in as in the first cloud, and as much flows out. So both clouds look the same at every time, and at the end both show the data. Who has moved where is different, but nobody asks for that.

## Explanation

This is the same family as diffusion. There, the picture gets the weight $\sqrt{\bar\alpha_t}$ and the noise $\sqrt{1 - \bar\alpha_t}$; here, $t$ and $1 - t$. From the velocity, the guess of the noise follows, and the other way around. What is gained: no schedule, numbers of the same size at all times, and paths that are less curved, so that fewer steps are enough.

The loss of the perfect network is not 0, but 1.63 in the example, for the same reason as [in diffusion](vision-noise-prediction-loss): where lines cross, nobody can know which one was meant.

If the lines did not cross, one step would do. *Reflow* makes use of this. Take the finished model, follow its curves from many pieces of noise, and join each piece with the picture where it *arrived*. These pairs cross much less. A second model learns from them, and its paths are nearly straight.

Take care with the direction of time. Many programs put the picture at the time 0 and the noise at 1. All signs are the other way round there.

## Afterwards

<details>
<summary>What does a flow matching model learn to predict?</summary>

At a point between noise and picture, the velocity: the way from the noise to the picture. With the squared error it learns the mean over all lines that pass there.

</details>

<details>
<summary>The training lines are straight. Why are the paths of the finished model curved?</summary>

The lines cross, and at a crossing the model can only give the mean direction. Along the way fewer lines are possible, so the mean changes, and the path bends.

</details>

<details>
<summary>What would have to be true for a single step to be enough?</summary>

The lines between noise and pictures would not cross. Pairs that were made by a finished model come close to that.

</details>
