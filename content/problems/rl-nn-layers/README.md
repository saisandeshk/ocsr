---
name: rl-nn-layers
title: A small network in place of the table (semi-gradient TD)
tags: [reinforcement-learning, neural-networks, backpropagation]
difficulty: Intermediate
---

## Statement

A table is too small for pictures, and [features](rl-feature-engineering) by hand take somebody who knows which ones. A network finds its own. It learns from the same surprise as the table did, by going downhill on its square. But the surprise contains the network twice: in the guess, and in the goal that the guess should reach. Which of the two should move?

The network has one hidden layer. For a batch $X$, $(B, D)$, and the four arrays `net = [W1, b1, W2, b2]` with the shapes $(D, H)$, $(H,)$, $(H, O)$, $(O,)$:

$$H = \max(0,\; X W_1 + b_1) \qquad\qquad Y = H W_2 + b_2$$

- `forward(net, x)` returns both, $H$ and $Y$, $(B, H)$ and $(B, O)$.
- `backward(net, x, h, g)` gets $g = \partial L / \partial Y$, $(B, O)$, for some loss $L$ and returns the list of the four gradients, in the shapes of `net`. Where $H$ is 0, nothing flows back.
- `td_step(net, x, r, x_next, done, gamma, lr, through)` takes one step for a network with $O = 1$, whose output is the worth $V$. For the surprises $\delta = r + \gamma\, (1 - \text{done})\, V(x') - V(x)$, all $(B,)$, the loss is $\frac{1}{2B} \sum \delta^2$. With `through=False`, $V(x')$ counts as a fixed number. With `through=True`, the gradient goes through it as well. Change `net` in place by `-lr` times the gradient, and return the loss from before as a `float`.

### Example

From $A$, one comes to $B$ or $C$, both equally often, without a reward. $B$ then pays 1 and ends, and $C$ pays 0 and ends. So $A$ is worth 0.5, $B$ 1 and $C$ 0.

```python
A, B, C = np.eye(3)
x, x_next = np.array([A, A, B, C]), np.array([B, C, A, A])
r, done = np.array([0.0, 0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0, 1.0])
for through in (False, True):
    net = init(3, 16, 1, np.random.default_rng(0))
    for _ in range(3000):
        loss = td_step(net, x, r, x_next, done, 1.0, 0.1, through)
    print(through, forward(net, np.eye(3))[1][:, 0].round(2), f"loss {loss:.4f}")
```

```text output
False [0.5 1.  0. ] loss 0.0625
True [0.5  0.75 0.25] loss 0.0312
```

The second one has the smaller loss, and the wrong values.

### Rules

- All gradients of a step are computed with the network from before the step.
- `forward` and `backward` change nothing.
- `x_next` holds some numbers for steps that ended a game, too. They must not have any effect.

### Hints

<details>
<summary>Hint 1: backwards through one layer</summary>

For $Y = H W + b$, the gradient of $W$ is $H^\top g$, that of $b$ is the sum of $g$ over the batch, and what goes on to $H$ is $g W^\top$.

</details>

<details>
<summary>Hint 2: two passes for the goal</summary>

With `through=True`, the network was used on two inputs. Go back through each of them with its own $g$, and add up the gradients. What is the derivative of $\frac{1}{2B}\delta^2$ with respect to $V(x')$?

</details>

## Theory

### Why the smaller loss is wrong

With three free values $a, b, c$, the four steps give the loss

$$\tfrac{1}{8}\Big((b - a)^2 + (c - a)^2 + (1 - b)^2 + (0 - c)^2\Big)$$

At the true values $\frac{1}{2}, 1, 0$, the last two terms are 0, but the first two are $\frac{1}{4}$ each. That is no error. $A$ is right on average, and the two surprises are the chance in the world. But the loss counts them.

It can be made smaller by moving $b$ and $c$ towards $a$. Set the derivatives to 0: $a = \frac{b + c}{2}$, $2b = a + 1$ and $2c = a$ give $\frac{1}{2}, \frac{3}{4}, \frac{1}{4}$. So $B$ and $C$ are bent to be *predictable* from $A$, though each of them had only to say what it pays.

### What the other one does

With the goal held fixed, a guess moves to what comes after it, never the other way around. $B$ learns only from what $B$ pays. Then $A$ learns from $B$ and $C$. This is the direction in which information flows: from the end of the game to its beginning.

This is no longer the gradient of any loss, which is why it is called a *semi-gradient*. So nothing guarantees that it goes downhill, and with networks [it sometimes does not](rl-target-networks).

## Explanation

The network does two things at once. The last layer is a [linear value function](rl-linear-approx) with the features $H$, and the first layer learns these features. `backward` hands the error on: from the output to the weights of the last layer, then through the active units to those of the first.

In PyTorch, the difference between the two is a single word. `target.detach()`, or a target that was computed under `torch.no_grad()`, is `through=False`. If it is missing, the training runs, the loss falls nicely, and the values are wrong. This is worth knowing, because the loss curve does not show it.

[DQN](research-dqn-td-target) takes such a network with one output for each action.

## Afterwards

<details>
<summary>What is a semi-gradient?</summary>

The gradient of the squared surprise with the goal held fixed. The goal contains the network as well, but this part of the derivative is left out.

</details>

<details>
<summary>Why not take the full gradient of the squared surprise?</summary>

It also punishes the chance in the world, and makes this smaller by moving the values of the next states towards the guess. In the end the loss is lower and the values are wrong. In a world without chance this problem does not arise.

</details>

<details>
<summary>Which mistake does a falling loss hide here?</summary>

A goal through which the gradient flows. In PyTorch, that is a missing `detach`. The loss falls even lower than in the right version.

</details>
