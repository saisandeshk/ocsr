---
name: research-ddpg-critic-target
title: Asking the critic which way to turn the wheel (DDPG)
tags: [reinforcement-learning, policy-gradient, control]
difficulty: Advanced
---

## Statement

A steering wheel has no list of actions. It stands at some angle, any angle, and nobody can compute the largest value over all of them at every step. *DDPG* does without the maximum. An *actor* $\mu(x)$ names one action, a number. A *critic* $Q(x, a)$ says what it is worth. And because the critic is a formula that one can differentiate, it also says in which direction a better action lies.

Here is the smallest case. A car is $x$ away from the middle of the lane, and steering by $a$ moves it to $x' = x + 0.5a$. The reward is $-(x^2 + 0.1 a^2)$: stay in the middle, and do not jerk the wheel. The actor has one weight, the critic three:

$$\mu_k(x) = -k\,x \qquad\qquad Q_w(x, a) = w_0\, x^2 + w_1\, x a + w_2\, a^2$$

For batches `x`, `a`, `r`, `x_next`, all $(B,)$, write

- `goals(r, x_next, w_frozen, k_frozen, gamma)`, $(B,)$: $y = r + \gamma\, Q^-\big(x', \mu^-(x')\big)$. The frozen actor names the action where [DQN](research-dqn-td-target) takes the maximum.
- `actor_slope(w, k, x)`, a `float`: the derivative of the mean of $Q_w(x, \mu_k(x))$ over the batch with respect to $k$, by the chain rule $\frac{\partial Q}{\partial a} \cdot \frac{\partial \mu}{\partial k}$.
- `ddpg_step(w, k, w_frozen, k_frozen, batch, lr_critic, lr_actor, gamma, tau)`: with `batch = (x, a, r, x_next)`, first the critic goes downhill on the mean of $\frac{1}{2}(Q_w(x, a) - y)^2$. Then the actor goes *uphill* along `actor_slope` with the new critic. Then both frozen ones [follow](rl-target-networks) by the part `tau`. Return the new `w`, `k`, `w_frozen`, `k_frozen`.

### Example

`drive` in the starter lets the car drive, puts all steps into a store, and learns from 64 of them after each. Some [noise that remembers](research-ddpg-ou-step) is added to its actions. The best $k$ can be computed for this world: 1.490.

```python
for sigma in (0.2, 0.0):
    for seed in range(3):
        ks = drive(3000, sigma, np.random.default_rng(seed))
        print(f"noise {sigma}: k after 300, 1,000, 3,000 steps:", end=" ")
        print(*(f"{ks[n - 1]:.3f}" for n in (300, 1000, 3000)))
```

```text output
noise 0.2: k after 300, 1,000, 3,000 steps: 1.455 1.488 1.490
noise 0.2: k after 300, 1,000, 3,000 steps: 1.357 1.478 1.490
noise 0.2: k after 300, 1,000, 3,000 steps: 1.855 1.496 1.490
noise 0.0: k after 300, 1,000, 3,000 steps: 0.000 0.000 0.000
noise 0.0: k after 300, 1,000, 3,000 steps: 0.000 0.000 0.000
noise 0.0: k after 300, 1,000, 3,000 steps: 0.000 0.000 0.000
```

Without noise, the car never turns the wheel, and the critic never learns what turning would do.

### Rules

- The goals are fixed numbers: no slope goes through them.
- `w` and `w_frozen` are arrays $(3,)$, `k` and `k_frozen` are numbers. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the critic is linear in its weights</summary>

Put $x^2$, $xa$ and $a^2$ into the columns of a matrix $F$, $(B, 3)$. Then the values are $F w$, and the gradient is the one of a [linear regression](linear-regression-gd-step).

</details>

<details>
<summary>Hint 2: two short derivatives</summary>

What is $\partial Q / \partial a$? Put $a = -kx$ into it. What is $\partial \mu / \partial k$? Multiply for each $x$ first, and take the mean after that.

</details>

## Theory

### Why the maximum is gone

Q-learning wants $\max_a Q(x', a)$. For a parabola one could compute it, for a network one would have to search. The actor is this search, done once and for all and stored in weights: it is trained to name the action at which the critic is largest. So $Q(x, \mu(x))$ takes the place of the maximum.

### What one compares it with

For a linear world with a squared cost, the best rule is known from control theory: $a = -kx$, with $k$ from the *Riccati equation*. Say the best rule earns $-P x^2$ from $x$ on. Then $P$ has to fit to itself:

$$P x^2 = \min_a \Big( x^2 + 0.1 a^2 + \gamma P (x + 0.5 a)^2 \Big)$$

Set the derivative with respect to $a$ to 0, and get $k = \frac{0.5\, \gamma P}{0.1 + 0.25\, \gamma P}$. With $\gamma = 0.9$, both equations hold for $P = 1.298$ and $k = 1.490$. The critic must end at $w = (-1 - \gamma P,\; -\gamma P,\; -0.1 - 0.25 \gamma P) = (-2.168, -1.168, -0.392)$. It does, though nobody has told it how the car moves.

## Explanation

The actor never sees a reward. It only hears from the critic: "a little more to the left would be better". If the critic is wrong somewhere, the actor finds this place, since it looks for the largest value, and errors upwards look like good actions. That is the weak point of the method. Its successor TD3 trains two critics and believes the smaller one, and SAC adds a reward for staying undecided.

The noise belongs to the driving, not to the goals. Too much of it drives the car far away, where $x^2$ is large and one step of the critic overshoots.

In a real network, `actor_slope` is what `(-critic(x, actor(x))).mean().backward()` computes, and only the weights of the actor are then changed.

## Afterwards

<details>
<summary>How does DDPG do without the maximum over the actions?</summary>

An actor names one action for each state. It is trained to name the one that the critic values most, so its action stands in for the maximum.

</details>

<details>
<summary>From what does the actor learn?</summary>

From the slope of the critic with respect to the action. By the chain rule, it is handed on to the weights of the actor, which then go uphill.

</details>

<details>
<summary>Why does the car need noise in its actions?</summary>

The actor always names the same action for the same state. The critic then sees no other ones, and cannot say whether they would be better.

</details>
