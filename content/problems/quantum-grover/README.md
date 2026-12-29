---
name: quantum-grover
title: Find one in a thousand with 25 questions (Grover's search)
tags: [quantum computing, search]
difficulty: Intermediate
---

## Statement

One of 1,024 boxes contains a prize, and nothing tells you where. You have to open 512 of them on average. A quantum computer needs 25 questions, and then it points at the right box almost surely. But if it asks 50, it is almost surely wrong.

The state has one amplitude $a_x$ for each of the $N$ boxes, and a measurement gives box $x$ with probability $a_x^2$. At the start all are equal, $a_x = 1/\sqrt N$. One round has two steps:

1. The question, put to all boxes at the same time: the amplitudes of the marked boxes change their sign.
2. Every amplitude is reflected at the mean $m$ of all of them: $a_x \leftarrow 2m - a_x$.

Write

- `chances(size, marked, rounds)`: carries out the rounds with a vector of `size` amplitudes. `marked` is a list of the marked boxes. Returns an array of `rounds + 1` numbers: the probability that a measurement gives a marked box, after 0, 1, 2, … rounds.
- `best_rounds(size, count)`: how many rounds one should make if `count` of the boxes are marked. With the angle $\theta = \arcsin\sqrt{\text{count}/\text{size}}$, the probability after $k$ rounds is $\sin^2((2k+1)\,\theta)$. Return the whole number $k \ge 0$ for which $(2k + 1)\,\theta$ is closest to $\pi/2$.

### Example

Four boxes, then a thousand. The last line has the best number of rounds for growing sizes.

```python
print(chances(4, [2], 3).round(3))
found = chances(1024, [700], 50)
print([(k, round(float(found[k]), 4)) for k in (0, 1, 10, 25, 50)])
print([best_rounds(4**i, 1) for i in range(1, 11)])
```

```text output
[0.25 1.   0.25 0.25]
[(0, 0.001), (1, 0.0088), (10, 0.3724), (25, 0.9995), (50, 0.0002)]
[1, 3, 6, 12, 25, 50, 100, 201, 402, 804]
```

With four times as many boxes, one needs twice as many questions.

### Rules

- `size` can be any number from 3 on, not only a power of 2. The numbers in `marked` are different from each other, and there is at least one.
- Fewer than half of the boxes are marked.
- `chances` really carries out the rounds. It does not use the formula with the sine, which is there to compare with.
- `best_rounds` returns an `int`. It is tested with sizes up to $2^{60}$, so it must not try one round after the other.

### Hints

<details>
<summary>Hint 1: one round by hand</summary>

Four boxes with the amplitudes ½, ½, ½, ½, and the third is marked. After the change of sign: ½, ½, −½, ½. What is the mean, and what does each amplitude become?

</details>

<details>
<summary>Hint 2: the closest whole number</summary>

Solve $(2k+1)\,\theta = \pi/2$ for $k$ as if it could be any number. Then round.

</details>

## Theory

### Two reflections are a rotation

All marked boxes always have the same amplitude, and so do all others. So the state is a point in a plane: one direction stands for "marked", the other for "not marked". Let $\varphi$ be its angle to the direction "not marked". The probability of a marked box is $\sin^2 \varphi$. At the start, it is $M/N$ for $M$ marked boxes, so $\varphi = \theta$.

The change of sign reflects the state at the axis "not marked": $\varphi$ becomes $-\varphi$. The second step reflects it at the starting state, which has the angle $\theta$: an angle $\alpha$ becomes $2\theta - \alpha$. Together:

$$\varphi \;\to\; -\varphi \;\to\; 2\theta + \varphi$$

Each round turns the state by $2\theta$. After $k$ rounds the angle is $(2k+1)\,\theta$. The best is a right angle. Whoever goes on turns past it.

### Why a square root?

For few marked boxes, $\theta \approx \sqrt{M/N}$. To get to a right angle, one needs about $\frac{\pi}{4}\sqrt{N/M}$ rounds. An amplitude grows by about $2/\sqrt N$ with each question, a probability by about $1/N$. The square root is the difference between the two. It has been proved that no quantum algorithm can do with fewer questions, apart from a constant factor.

## Explanation

The reflection at the mean needs no knowledge of the marked box, so it is a fixed circuit. Only the first step asks something. The question is a program that recognizes a right answer, and it is asked for all boxes at once. This alone gives nothing: a measurement right after it finds the box with probability $1/N$, since a sign is not visible. The second step turns the sign into a larger amplitude.

One has to know roughly how many boxes are marked, or one does not know when to stop. If one does not know it, one tries growing random numbers of rounds, and still needs only about $\sqrt{N/M}$ in total.

What is it good for? Any search in which answers can be checked, such as for a secret key. A key of 128 bits would need about $2^{64}$ rounds in place of $2^{127}$ tries. That is why longer keys are advised. But the rounds have to come one after the other, and each is a large circuit without a mistake. Nobody can build this today. And a sorted list, or a problem with some structure, is searched much faster by an ordinary computer.

## Afterwards

<details>
<summary>How many questions does Grover's search need for N boxes with one prize?</summary>

About π/4 times the square root of N. Without a quantum computer, it is N/2 on average.

</details>

<details>
<summary>What do the two steps of a round do?</summary>

The first changes the sign of the marked amplitudes. The second reflects all of them at their mean, which makes the marked ones larger. Together they turn the state by a fixed angle.

</details>

<details>
<summary>What happens if one makes twice as many rounds as needed?</summary>

The state turns past its goal, and the probability goes back to almost 0.

</details>
