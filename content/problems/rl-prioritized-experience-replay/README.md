---
name: rl-prioritized-experience-replay
title: Look again at what surprised you (prioritized replay)
tags: [reinforcement-learning, data-structures, sampling]
difficulty: Advanced
---

## Statement

In a [buffer](rl-experience-replay-buffer) of 100,000 steps, one single step has reached the treasure. All others say what the player knows already. Drawn by chance, the treasure comes up once in 100,000. *Prioritized replay* draws a step the more often, the larger the surprise was when the player last learned from it.

Two problems come with it. The surprises change all the time, and with 100,000 numbers one cannot add them all up for each draw. A tree of sums helps: every node holds the sum of its two children, the root the total.

```text
              10                    draw a number between 0 and 10, say 6.5
           /      \
         4          6               6.5 is not below 4: go right, 2.5 is left
        / \        / \
       3   1      2   4             2.5 is not below 2: go right, 0.5 is left
step   0   1      2   3             step 3
```

And whoever draws some steps more often learns from a distorted world. So each step gets a weight that takes this back.

Write a class `Priorities`.

- `Priorities(size)` has room for `size` steps, a power of two. All priorities are 0 at the start.
- `set(i, priority)` gives step `i` a priority of at least 0. It changes the nodes on the way to the root, and no others.
- `total` is the sum of all priorities, a float.
- `find(x)` returns the step to which a number $0 \le x <$ `total` belongs, an `int`: the first $i$ for which $p_0 + \dots + p_i > x$.
- `sample(n, beta, rng)` draws `rng.random(n)`, multiplies the numbers by the total, and finds a step for each. It returns the steps, $(n,)$, and their weights, $(n,)$. With $P_i = p_i / \text{total}$ and $N$ for the number of steps with a priority above 0, the weight is

$$w_i = \left(\frac{1}{N\, P_i}\right)^{\beta}$$

### Example

100,000 steps. All have a surprise of 0.0001, and one has a surprise of 5. How often does it come up in 1,000 draws? And what is the mean surprise of the whole buffer, estimated from the draws, without weights and with them?

```python
surprise = np.full(2**17, 0.0)
surprise[:100_000] = 0.0001
surprise[77_777] = 5.0
tree = Priorities(2**17)
for i in np.flatnonzero(surprise):
    tree.set(i, surprise[i])
steps, weights = tree.sample(1000, beta=1.0, rng=np.random.default_rng(0))
print("the treasure came up", np.sum(steps == 77_777), "times")
print("without weights:", round(surprise[steps].mean(), 5))
print("with weights:   ", round((weights * surprise[steps]).mean(), 5))
print("the truth:      ", round(surprise[:100_000].mean(), 5))
```

```text output
the treasure came up 360 times
without weights: 1.80006
with weights:    0.00015
the truth:       0.00015
```

### Rules

- `set` and `find` look at about $\log_2$ `size` nodes, so that a million calls are possible.
- A step with the priority 0 is never found, whatever `x` is. Rounding may put `x` a hair too high. Then the answer is still a step with a priority above 0.
- `sample` is only called if the total is above 0. All chance comes from `rng`.

### Hints

<details>
<summary>Hint 1: a tree in an array</summary>

Take an array of the length `2 * size`. The root is at 1, and the children of node $k$ are at $2k$ and $2k + 1$. Then the priorities stand at `size` to `2 * size - 1`. Where is the parent of $k$?

</details>

<details>
<summary>Hint 2: down the tree</summary>

At a node, compare $x$ with the sum of the left child. If it is smaller, go left. If not, take the left sum away from $x$, and go right.

</details>

<details>
<summary>Hint 3: a right child that is empty</summary>

If $x$ is too high by a rounding error, the way leads into a part of the tree whose sum is 0. How can you notice this before you go there?

</details>

## Theory

### What the weights take back

Let $f_i$ be anything that is computed from step $i$, for example a gradient. The buffer means the plain mean, $\frac{1}{N}\sum_i f_i$. With draws by priority, step $i$ comes with the probability $P_i$. With $\beta = 1$, the mean of $w_i f_i$ is

$$\sum_i P_i \cdot \frac{1}{N P_i} \cdot f_i = \frac{1}{N} \sum_i f_i$$

So the network learns the same on average as with plain draws, and from better chosen examples. This is [importance sampling](data-science-importance-sampling). With $\beta = 0$, all weights are 1, and nothing is taken back.

One usually begins with $\beta = 0.4$ and goes up to 1. At the beginning, all targets are wrong anyway, and speed counts for more than being right on average.

### From a surprise to a priority

The surprise $\delta_i = r + \gamma \max_b Q(t, b) - Q(s, a)$ is known only when the player learns from the step. So a new step gets the largest priority of all, which makes sure that it is seen once. After that, one sets $p_i = (|\delta_i| + 0.01)^{0.6}$ or similar. The small number keeps every step alive. The exponent below 1 dampens the largest ones: a step whose reward was a mistake of the sensor surprises forever.

## Explanation

The leaves stand behind the inner nodes in one array, and the parent of $k$ is `k // 2`. There are no objects and no pointers.

`set` computes each sum anew from the two children. One could add the difference to all nodes on the way instead. That is shorter, and after a million changes the rounding errors have piled up, and the root is no longer the sum of the leaves.

Libraries divide the weights by the largest one, so that they only make steps smaller and never larger. And they cut the range from 0 to the total into $n$ equal parts and draw one number from each. That spreads the batch.

## Afterwards

<details>
<summary>Which steps does prioritized replay draw more often, and why?</summary>

Those with a large surprise, the difference between what the player expected and what the step says. From the others, there is little to learn.

</details>

<details>
<summary>Why does each drawn step need a weight?</summary>

Steps that are drawn more often count more, and the player would learn a distorted picture of the world. The weight is one divided by how much more often the step was drawn.

</details>

<details>
<summary>How does one draw by priorities that change all the time?</summary>

With a tree of sums. To change one priority or to find the step for a random number, one walks from the leaf to the root or back, about 17 nodes for 100,000 steps.

</details>
