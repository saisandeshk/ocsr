---
name: rl-robotic-arm
title: Which way do the joints turn, so that the hand gets there? (inverse kinematics)
tags: [robotics, optimization]
difficulty: Advanced
---

## Statement

An arm has a few joints, and each can turn. If one knows all angles, one can calculate where the hand is. The question that counts is the other one: the hand should go *there*, so what do the joints have to do? For that there is no formula if there are more than a few joints, and often there are many solutions.

![An arm with four joints on its way to a point, in steps](plot.svg)

One solves it in small steps. For small changes, the hand moves along with the angles in a line: $\Delta \text{hand} \approx J\, \Delta\theta$. The matrix $J$, the *Jacobian*, says how fast the hand moves if a single joint turns. One looks for the small turn that brings the hand closer, does it, and calculates anew.

The arm lies in the plane, and begins at the point (0, 0). The link $i$ has the length $\ell_i$ and points in the direction $\varphi_i = \theta_1 + \dots + \theta_i$, since each joint turns everything behind it.

Write three functions. `angles` and `lengths` have the shape $(n,)$.

- `hand(angles, lengths)` returns the place of the hand, $(2,)$: the sum of $\ell_i (\cos \varphi_i, \sin \varphi_i)$.
- `jacobian(angles, lengths)` returns $J$, $(2, n)$: in column $j$ the derivative of the place of the hand by $\theta_j$.
- `reach(target, angles, lengths, steps, damping)` does so many steps from the given angles and returns the last angles. With $e$ as the way from the hand to the target, shortened to the length 0.5 if it is longer, one step is

$$\Delta\theta = J^\top (J J^\top + d^2 I)^{-1} e$$

### Example

```python
lengths = np.array([1.0, 1.0, 0.7, 0.5])
start = np.array([0.4, 0.3, 0.3, 0.2])
target = np.array([-0.6, 1.4])
print("hand at", hand(start, lengths).round(2))
for steps in (1, 5, 20):
    angles = reach(target, start, lengths, steps, damping=0.3)
    print(f"{steps:2} steps: hand at {hand(angles, lengths).round(3)}")
far = reach(np.array([0.0, 9.0]), start, lengths, 200, damping=0.3)
print("out of reach:", hand(far, lengths).round(2))
```

```text output
hand at [2.25 2.09]
 1 steps: hand at [1.763 1.895]
 5 steps: hand at [-0.04   1.349]
20 steps: hand at [-0.6  1.4]
out of reach: [0.07 3.18]
```

### Rules

- `damping` is above 0. The target need not be within reach: then the arm stretches toward it.
- `angles` is not changed.

### Hints

<details>
<summary>Hint 1: what does a joint move?</summary>

The joint $j$ turns all links from $j$ on, and none before. If a link turns by a small angle, its end moves at a right angle to it: the derivative of $(\cos \varphi, \sin \varphi)$ is $(-\sin \varphi, \cos \varphi)$.

</details>

<details>
<summary>Hint 2: sums from the back</summary>

Column $j$ is a sum over all links from $j$ to the end. `np.cumsum` over the reversed array gives all these sums at once.

</details>

## Theory

### Many solutions, and the smallest one

With two joints there are two ways to reach a point, the elbow up or down. With four there are infinitely many. $J^\top (J J^\top)^{-1} e$ is the one among all turns that bring the hand to the target, as far as the line is right, with the smallest $\lVert \Delta\theta \rVert$. So the arm does not move more than it has to.

### Why the damping?

If the arm is stretched out, no joint can move the hand further outward. In this direction, $J$ has nothing to offer, $J J^\top$ has an eigenvalue close to 0, and its inverse is huge: the joints would turn wildly to win a millimeter. Such a pose is called a *singularity*.

The term $d^2 I$ bounds the turns, and so does the limit for $e$: the straight line is right for short ways only. In directions in which the hand moves well, it hardly matters. Where it cannot move, the step goes to 0. It is the same thing as the penalty of [ridge regression](regularized-linear-models-ridge-regression), and with it the arm stretches calmly toward a target that it cannot reach.

## Explanation

The method is that of Gauss and Newton with a damping, as Levenberg and Marquardt used it: linearize, solve, repeat. The same steps fit curves to data, and the position of a camera to what it sees.

Real arms have six or seven joints in space, with limits for each angle and with things that are in the way. These become further terms of the same problem.

Learning comes into it when there is no good model: for cloth, for a grip that can slip, for an arm with play in its joints. Even then one lets the network say where the hand should go, and leaves the turning of the joints to a formula like this one. What is known need not be learned.

## Afterwards

<details>
<summary>How does an arm find the angles that bring its hand to a point?</summary>

In small steps. The Jacobian says how the hand moves for small turns, and one solves for the turn that brings it closer, again and again.

</details>

<details>
<summary>What is a singularity of an arm, and what does one do about it?</summary>

A pose in which the hand cannot move in some direction, for example with the arm stretched out. A damping term keeps the joints from turning wildly there.

</details>
