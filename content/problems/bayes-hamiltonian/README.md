---
name: bayes-hamiltonian
title: Sample by letting a ball roll (Hamiltonian Monte Carlo)
tags: [sampling, bayesian statistics, physics]
difficulty: Mastery
---

## Statement

A [random walk](data-science-mcmc-metropolis-hastings) through a distribution goes to and fro. In many dimensions it has to take tiny steps, or nearly every proposal is refused, and after thousands of steps it is close to where it began. Stan, PyMC and most other programs for Bayesian statistics do something else. They turn the distribution into a landscape, where likely places are low, kick a ball in a random direction, and let it roll for a while. It gets far, and it still ends at a place that is almost always accepted.

The place is $x$ and the momentum $p$, both of shape `(d,)`. `log_p(x)` is the logarithm of the density, up to a constant, and `grad(x)` is its gradient, `(d,)`. The *energy* is

$$H(x, p) = -\ln \text{density}(x) + \frac{1}{2} \sum_i p_i^2$$

A rolling ball keeps its energy and follows $\dot x = p$, $\dot p = \nabla \ln \text{density}(x)$. A computer needs steps for that. The *leapfrog* with the step $\varepsilon$ is half a step for $p$, a full step for $x$ with the new $p$, and half a step for $p$ with the gradient at the new $x$:

$$p \leftarrow p + \tfrac{\varepsilon}{2} \nabla \ln \text{density}(x), \qquad x \leftarrow x + \varepsilon p, \qquad p \leftarrow p + \tfrac{\varepsilon}{2} \nabla \ln \text{density}(x)$$

Write three functions.

- `energy(log_p, x, p)` returns $H$ as a `float`.
- `leapfrog(grad, x, p, step, count)` returns the pair `(x, p)` after `count` of these steps.
- `sample(log_p, grad, x, step, count, n, rng)` returns `n` places, `(n, d)`, and the share of the proposals that were accepted. For each place: draw a new momentum with `rng.normal(size=d)`, roll for `count` steps, draw `u = rng.random()`, and go to the end of the way if $\ln u < H_{\text{before}} - H_{\text{after}}$. Otherwise stay. Write down where you are in both cases.

### Example

A ball that rolls for 1,000 steps around the center: its energy is hardly changed. Then two numbers with a correlation of 0.999, which form a long narrow ridge. Both methods compute the same number of gradients or densities. `worth` says how many independent draws the first coordinate is worth.

```python
x, p = np.array([1.0]), np.array([0.0])
log_p, grad = lambda x: -0.5 * (x @ x), lambda x: -x
x2, p2 = leapfrog(grad, x, p, step=0.2, count=1000)
print(energy(log_p, x, p), round(energy(log_p, x2, p2), 4))

P = np.linalg.inv([[1, 0.999], [0.999, 1]])
log_p, grad = lambda x: -0.5 * x @ P @ x, lambda x: -P @ x
rng = np.random.default_rng(0)
places, accepted = sample(log_p, grad, np.zeros(2), 0.04, 40, 1000, rng)
print(round(accepted, 2), round(worth(places[:, 0])))

x, walked = np.zeros(2), []
for _ in range(41_000):
    new = x + 0.05 * rng.normal(size=2)
    if np.log(rng.random()) < log_p(new) - log_p(x):
        x = new
    walked.append(x[0])
print(round(worth(np.array(walked))))
```

```text output
0.5 0.4978
0.84 398
9
```

### Rules

- `leapfrog` calls `grad` exactly `count + 1` times, since the gradient at the end of one step is the one at the beginning of the next. `count` is at least 1.
- The draws come from `rng` in the order that is described, for every place, also if the proposal is refused.
- If a step is too large, the ball flies away and the energy becomes `inf` or `nan`. Such a proposal is refused.
- The start `x` is not one of the `n` places. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two half steps make one</summary>

Between two steps, $p$ gets a half step at the end of the first and a half step at the beginning of the second, with the same gradient. So only the very first and the very last one are half steps.

</details>

<details>
<summary>Hint 2: which energy is the one before?</summary>

The one with the new momentum, at the place where you are now. The old momentum is forgotten: the new one is drawn for each place.

</details>

## Theory

### Why it samples the right distribution

Look at $x$ and $p$ together, with the density $e^{-H(x, p)}$, up to a constant. It is the product of the density of $x$ and a normal distribution for $p$. So if we sample the pair correctly and forget $p$, we have the right $x$. Drawing a new $p$ from the normal distribution keeps the pair correct. For the rolling, two properties of the leapfrog are needed.

- *It can be turned around.* Start at the end with $-p$, and you come back exactly to the beginning. Each of the three small updates can be undone in the same way.
- *It keeps volume.* In each of the updates, one of the two is moved by an amount that depends only on the other one. Such a move shears a region and does not change its volume.

So the way from a region to another one and the way back are equally wide, and it is enough to accept with probability $\min(1, e^{H_{\text{before}} - H_{\text{after}}})$. This is the rule of Metropolis for the pair $(x, p)$. It repairs whatever error the steps have made.

### Why nearly everything is accepted

With exact motion, $H$ would not change at all. The leapfrog makes an error of the order $\varepsilon^2$ in the energy, and this error does not grow with the number of steps: it swings up and down. The simple method that moves $x$ and $p$ at the same time has no such property. Its ball gains energy with each round.

## Explanation

The gain is distance. A walk with steps of the size $w$ needs about $(L/w)^2$ steps for a distance $L$, because it keeps turning around. A rolling ball needs $L/w$. In $d$ dimensions the steps of the walk must be about $1/\sqrt{d}$ in size, and those of the ball about $1/d^{1/4}$. So with 10,000 parameters, the walk is hopeless and the ball is not.

It needs the gradient of the density, and that is why it became common only when programs could compute gradients on their own. The authors are Duane, Kennedy, Pendleton and Roweth, who used it in 1987 for computations with quarks.

Two numbers have to be chosen. If the step is too large, the energy is off and everything is refused. The right size makes about 65 to 80 % of the proposals succeed, and programs adjust it during a first phase. If `count` is too small, one gets a random walk again. If it is too large, the ball rolls back to where it started, and the work is wasted. In the worst case the time fits the period of one coordinate, which then comes back to nearly the same value each time. The variant called NUTS, which most programs use, stops when the ball begins to turn around.

It cannot jump. If there are two hills with a deep valley between them, the ball stays at one of them, as the walk does. And whole numbers have no gradient, so they have to be summed out or sampled in another way.

## Afterwards

<details>
<summary>What does Hamiltonian Monte Carlo need that a random walk does not?</summary>

The gradient of the logarithm of the density. It drives the ball toward likely places.

</details>

<details>
<summary>Why is there still a step in which a proposal can be refused?</summary>

The motion is computed in finite steps, so the energy changes a little. Accepting with a probability that depends on this change removes the error completely.

</details>

<details>
<summary>Which two properties of the leapfrog make the method correct?</summary>

It can be turned around, by starting at the end with the opposite momentum, and it keeps volume.

</details>
