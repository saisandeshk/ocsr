---
name: research-ddpg-ou-step
title: Shaking on the spot, or wandering off (noise that remembers)
tags: [reinforcement-learning, research, exploration]
difficulty: Intermediate
---

## Statement

To find something new, an agent adds noise to its actions. If the action is how hard to press the pedal, and the noise is drawn anew in each step, the car shakes on the spot: a little forward, a little back, 50 times a second. The mass of the car evens it out, and it never gets anywhere.

The authors of DDPG (Lillicrap and others, 2015) used a noise that remembers. If it has pushed forward a moment ago, it probably still does. It wanders off and is pulled back to 0, like a ball on a rubber band. In physics it is called the process of *Ornstein and Uhlenbeck*:

$$x_{t+1} = x_t - \theta\, x_t\, \Delta t + \sigma \sqrt{\Delta t}\; z_t, \qquad z_t \sim N(0, 1), \qquad x_0 = 0$$

![White noise and noise that remembers, with the same spread, and how far a car gets with each](plot.svg)

Write three functions. $\theta \Delta t$ lies between 0 and 1.

- `wander(z, theta, sigma, dt)` returns the noise $x_1, \dots, x_T$, $(T,)$, for the random numbers `z`, $(T,)$.
- `sigma_for(spread, theta, dt)` returns the $\sigma$ with which the noise has this standard deviation in the long run.
- `memory(theta, dt)` returns after how many steps the correlation of the noise with itself has fallen to $1 / e$. It is a float.

### Example

Both kinds of noise have the spread 1. A car with friction gets the noise as its force.

```python
def distance(force):
    place = speed = farthest = 0.0
    for f in force:
        speed = 0.95 * speed + 0.05 * f
        place += speed
        farthest = max(farthest, abs(place))
    return farthest

rng = np.random.default_rng(0)
print("memory:", round(memory(0.05, 1.0), 1), "steps")
z = rng.normal(size=(200, 1000))
slow = [wander(row, 0.05, sigma_for(1.0, 0.05, 1.0), 1.0) for row in z]
print("spread:", np.std(z).round(2), np.std(slow).round(2))
print("distance:", np.mean([distance(row) for row in z]).round(),
      np.mean([distance(row) for row in slow]).round())
```

```text output
memory: 19.5 steps
spread: 1.0 1.0
distance: 36.0 214.0
```

### Rules

- `sigma_for` is exact for the formula above, with its finite steps, and not only for small $\Delta t$.
- `z` is not changed.

### Hints

<details>
<summary>Hint 1: one number instead of two</summary>

With $a = 1 - \theta \Delta t$, the rule is $x_{t+1} = a\, x_t + \sigma \sqrt{\Delta t}\, z_t$. Each step keeps the share $a$ and adds something new.

</details>

<details>
<summary>Hint 2: when the spread no longer changes</summary>

The variance after a step is $a^2 V + \sigma^2 \Delta t$. In the long run it is the same as before: $V = a^2 V + \sigma^2 \Delta t$.

</details>

## Theory

### How far memory reaches

After $k$ steps, the share $a^k$ of the old value is left. So the correlation is $a^k$ too, and it falls to $1/e$ at $k = -1 / \ln a$. With $\theta \Delta t = 0.05$, that is about 20 steps.

### Why it gets further

The forces of $k$ steps with independent noise mostly cancel. Their sum has the spread $\sqrt k$. If the noise keeps its sign for about $m$ steps, there are only $k / m$ independent pushes, each $m$ times as large, and the sum has the spread $\sqrt{k / m} \cdot m = \sqrt{k m}$. So the car gets further by a factor of about $\sqrt{2m}$, with the same strength in each single step.

## Explanation

The two rows have the same spread. What differs is how long the noise stays on one side, and for a body with mass that is all that counts.

Later work found that independent noise does as well in many of the usual tests, and it has fewer numbers to set. In others, a noise in between is best, whose memory reaches over all lengths a little. It is called *pink*. So the right memory depends on how sluggish the body is.

`dt` is written out so that the same $\theta$ and $\sigma$ describe the same noise if one calculates in smaller steps. Without the root, half as large steps would give another spread.

## Afterwards

<details>
<summary>Why does independent noise explore badly if an action is a force on a heavy body?</summary>

The pushes cancel each other from step to step, and the body stays where it is. Noise that keeps its direction for a while takes it away.

</details>

<details>
<summary>What do the two parts of the Ornstein-Uhlenbeck rule do?</summary>

One pulls the value back toward 0, the other one adds something random. Together they give a wandering value with a fixed spread.

</details>
