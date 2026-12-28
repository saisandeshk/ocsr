---
name: rl-mountain-car
title: Away from the goal, to get there (mountain car)
tags: [reinforcement-learning, control]
difficulty: Intermediate
---

## Statement

A car stands in a valley and is to get up the hill on the right. Its engine is too weak: with full power to the right, it gets a little way up and rolls back. The solution is to drive *left* first, up the other side, and take a run. Nobody can find that by always getting a little closer. And since the only reward waits at the top, an agent that tries things at random has never seen one, even after 20,000 steps.

A little physics solves it without any learning. Pushing in the direction in which the car is moving always adds energy, like on a swing.

For an agent that is to find it by itself, one gives a hint: a reward for height. But hints are dangerous. If one pays for each step at which the car is high up, it stays on the hill on the left and collects. There is one kind of hint that cannot mislead. It pays only for *changes* of a quantity $\Phi$, the potential:

$$r'_t = r_t + \gamma\, \Phi(s_{t+1}) - \Phi(s_t)$$

Write three functions. `move(x, v, push)` is given and returns the next place and speed. `push` is -1, 0 or 1.

- `steps_to_goal(policy, most)` starts at $x = -0.5$ with the speed 0, and returns after how many steps the car is at $x \ge 0.5$, or `None` if it is not there after `most` steps. `policy(x, v)` returns the push.
- `swing(x, v)` is the policy that pushes in the direction of the speed, and to the right if the car stands still.
- `shaped(rewards, potentials, gamma)` returns the rewards with the hint, $(T,)$. `rewards` has the shape $(T,)$ and `potentials` the shape $(T + 1,)$: the potential before each step, and that after the last one.

### Example

```python
print("always right:", steps_to_goal(lambda x, v: 1, 20_000))
print("swing:       ", steps_to_goal(swing, 20_000))

def total(rewards, gamma=0.9):
    return round(float(rewards @ gamma ** np.arange(len(rewards))), 3)

# Two ways of three steps, both from the height 1 to the height 5.
r = np.array([-1.0, -1.0, -1.0])
high, low = np.array([1.0, 9.0, 9.0, 5.0]), np.array([1.0, 0.0, 2.0, 5.0])
print("paid for height:", total(r + high[1:]), total(r + low[1:]))
print("paid for change:", total(shaped(r, high, 0.9)), total(shaped(r, low, 0.9)))
```

```text output
always right: None
swing:        124
paid for height: 18.44 3.14
paid for change: -0.065 -0.065
```

### Rules

- The start counts as step 0. If the car were at the goal at once, the answer would be 0.
- `policy` is asked once before each step.

### Hints

<details>
<summary>Hint 1: look before you drive</summary>

In each round: is the car at the goal? Then return the number of steps so far. Otherwise ask the policy and move.

</details>

## Theory

### Why the hint does not mislead

Add up the additional rewards of a whole game, discounted. Each $\Phi(s_t)$ comes up twice, once with a plus and once with a minus, and all of them cancel but the first and the last:

$$\sum_{t=0}^{T-1} \gamma^t \big(\gamma \Phi(s_{t+1}) - \Phi(s_t)\big) = \gamma^T \Phi(s_T) - \Phi(s_0)$$

The start is the same for all policies. If $\Phi$ is 0 at the end of a game, nothing is left that depends on the way. So the best policy with the hint is the best one without it. Andrew Ng, Daishi Harada and Stuart Russell showed this in 1999, and also that no other kind of hint has this property in general.

What the hint changes is how quickly it is found. The reward does not come after a hundred steps any more but with each one.

### The energy

The speed changes by a part that comes from the hill and by a part that comes from the engine. The hill gives back what it has taken. The engine adds energy if it pushes along with the motion, and takes it away if it pushes against it. So `swing` gains in each step.

## Explanation

In the example, both ways have the same shaped total, though one of them stayed high up in between. Paid for height, the way over the peak looks better by far, and an agent would learn to stay there.

Famous cases have shown what goes wrong otherwise. An agent that was to win a boat race got points for targets on the way. It went around in a small circle in which the targets came back again and again, caught fire, and had more points than any that reached the finish.

The mountain car is a small world with two numbers as its state. It has been a test for learning programs since 1990, because it punishes everybody who cannot look ahead.

## Afterwards

<details>
<summary>How can one give an agent a hint without changing what the best behavior is?</summary>

By paying only for the change of a potential: gamma times the new value minus the old one. Over a whole game, everything on the way cancels.

</details>

<details>
<summary>Why does an agent that tries things at random not learn the mountain car?</summary>

The only reward is at the top, and chance never leads there. The car would have to swing back and forth in time for more than a hundred steps.

</details>
