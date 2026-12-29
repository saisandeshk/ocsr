---
name: dist-phi-accrual
title: Dead, or only late? (a detector with a level of suspicion)
tags: [distributed-systems, probability, statistics]
difficulty: Intermediate
---

## Statement

Every server says "I am here" once a second. If one of them is silent, how long should one wait before giving it up? After two seconds, one wakes people up for every hiccup of the network. After thirty, users look at an error for half a minute. And the right number for a server in the same room is wrong for one on another continent.

A better detector does not answer yes or no. It says *how unusual* the silence is, compared with what this server has done so far. Whoever listens decides at which level they act. The level is called $\varphi$ (phi), and the detector is used in Cassandra and Akka.

Let the *gaps* between the last signs of life have the mean $\mu$ and the standard deviation $\sigma$, and assume that they follow a normal distribution. If the last sign came $t$ seconds ago, the probability that the next one comes even later than now is

$$
P(t) = \frac{1}{2} \, \operatorname{erfc}\left( \frac{t - \mu}{\sigma \sqrt 2} \right)
\qquad \text{and} \qquad
\varphi(t) = -\log_{10} P(t)
$$

So $\varphi = 1$ means that a living server is silent for so long in one of 10 cases, and $\varphi = 3$ in one of 1,000. The function `math.erfc` exists.

Write a class `Detector(size=100, least=0.05)`.

- `beat(now)` notes a sign of life at the time `now`.
- `phi(now)` returns the level of suspicion at the time `now`.
- `patience(level)` returns how many seconds after the last sign of life `phi` reaches this level.

### Example

Two servers send a sign every second. One is as regular as a clock, the other one is on a bad line.

```python
rng = np.random.default_rng(0)
near, far = Detector(), Detector()
for spread, detector in ((0.05, near), (0.4, far)):
    for i in range(200):
        detector.beat(i + rng.normal(0, spread))

for late in (1.0, 1.2, 1.5, 2.0, 3.0):
    print(f"{late:4} {near.phi(199 + late):8.2f} {far.phi(199 + late):8.2f}")
print([round(d.patience(8), 2) for d in (near, far)])
```

```text output
 1.0     0.17     0.20
 1.2     2.16     0.32
 1.5    11.30     0.55
 2.0    44.40     1.16
 3.0   178.68     3.30
[1.39, 4.11]
```

The same silence of two seconds means that the first server is dead, with near certainty, and says little about the second one.

### Rules

- Only the last `size` gaps count, or fewer if there are not so many yet.
- $\sigma$ is computed with division by the number of gaps, and is never taken smaller than `least`. Otherwise a perfectly regular server would be dead after a millisecond.
- Until there are two signs of life, nothing is known: `phi` is 0, and `patience` is infinite.
- If the probability is so small that `erfc` gives 0, `phi` is infinite.
- `level` is greater than 0. `patience` has to be right to a millionth of a second for levels up to 12.

### Hints

<details>
<summary>Hint 1: the last gaps</summary>

`deque(maxlen=size)` throws out the oldest entry by itself. `statistics.pstdev` or two sums give the standard deviation.

</details>

<details>
<summary>Hint 2: the way back from the level</summary>

`phi` grows with the time. So one can search for the right time by halving an interval. Or one asks `statistics.NormalDist().inv_cdf`. It returns the $z$ for which the share $p$ of the distribution is smaller. For $p$ very close to 1 it has no digits left, and by symmetry one can ask for the small side.

</details>

## Theory

### How often is it a false alarm?

If one acts at the level $\varphi$, then for each gap there is a chance of $10^{-\varphi}$ that a living server is declared dead. With one sign per second, there are 86,400 gaps a day:

- $\varphi = 3$: 86 false alarms a day for each server,
- $\varphi = 5$: about one a day,
- $\varphi = 8$: one in three years, if the assumption holds.

The time until a real failure is noticed grows slowly with this. The normal distribution falls off quickly: for $\varphi = 3$ one waits for $\mu + 3.1 \sigma$, for $\varphi = 8$ only for $\mu + 5.6 \sigma$. The additional safety is cheap.

## Explanation

A detector of failures cannot be right all the time. A server that is dead and one whose messages are on their way for very long look the same from outside. So the only choice is *which* error one prefers, a late alarm or a false one. This detector separates two things that a fixed time limit mixes up: the measurement, which adapts itself to the line, and the decision, which may be different for each listener. At $\varphi = 1$ one may stop sending new work there, and only at $\varphi = 8$ move its data.

The weak point is the normal distribution. Real gaps have a much heavier tail: a pause in which a program cleans up its memory takes seconds, and by the normal distribution it should not occur in a million years. So the numbers above are too good. Cassandra assumes an exponential distribution instead, and its default level is 8. There, $\varphi = 8$ means that one waits for $8 \ln 10 \approx 18$ times the mean gap.

If all servers become suspicious at the same moment, it is most likely the one who is asking who has lost the network. A good system takes a moment to think before it declares half of the world dead.

And the most important point: a server that has been declared dead may still live, and may still write. Against this, no detector helps, only [a number that makes its writes invalid](dist-fencing).

## Afterwards

<details>
<summary>What does a level of 3 mean in a phi accrual detector?</summary>

A server that is alive would be silent for so long in only one of a thousand cases, judging by its earlier gaps.

</details>

<details>
<summary>What is better about it than a fixed time limit?</summary>

It learns from each server what is normal for it. And it gives a level in place of a yes or no, so that different listeners can act at different levels.

</details>

<details>
<summary>Why can no failure detector always be right?</summary>

A dead server and a very slow network look the same from outside. One can only choose between late alarms and false ones.

</details>
