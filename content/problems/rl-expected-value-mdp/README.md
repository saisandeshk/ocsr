---
name: rl-expected-value-mdp
title: How good is it to stand here?
tags: [reinforcement-learning, probability, linear-algebra]
difficulty: Intermediate
---

## Statement

A robot walks through a building by a fixed habit: in each room, it takes each door with a certain probability. In some rooms it finds a reward, in others it loses something. How much is it worth to be in a room? The *value* of a room is the [discounted sum](rl-compute-discounted-return) of all rewards from there on, averaged over everything that can happen. There are two ways to find it: watch the robot many times, or know the building and solve an equation.

There are $S$ rooms. `P` is $(S, S)$, and `P[s, t]` is the probability to go from $s$ to $t$. `R` is $(S,)$, the reward for being in a room, which is paid every time that the robot is there.

- `exact_values(P, R, gamma)` returns the values of all rooms, $(S,)$, for $\gamma < 1$. They solve

$$V = R + \gamma P V$$

- `watched_values(walks, R, gamma)` estimates them from walks. Each walk is a list of rooms. For every walk and every room in it, take the discounted sum from the *first* visit of this room to the end of the walk. The estimate for a room is the mean of these sums over all walks in which it occurs, and `nan` for a room that no walk has entered.
- `error_of(estimate, exact)` returns the largest absolute difference over all rooms that were entered, a `float`.

### Example

Three rooms: a corridor, a kitchen with a reward, and an exit that one never leaves.

```python
P = np.array([[0.5, 0.3, 0.2], [0.6, 0.2, 0.2], [0.0, 0.0, 1.0]])
R = np.array([-1.0, 5.0, 0.0])
exact = exact_values(P, R, gamma=0.9)
print(exact.round(3))

rng = np.random.default_rng(0)
def walk(length=60):
    rooms = [0]
    while len(rooms) < length:
        rooms.append(int(rng.choice(3, p=P[rooms[-1]])))
    return rooms

for n in (10, 100, 3000):
    guess = watched_values([walk() for _ in range(n)], R, 0.9)
    print(f"{n:4} walks: at most {error_of(guess, exact):.3f} off")
```

```text output
[1.737 7.241 0.   ]
  10 walks: at most 2.096 off
 100 walks: at most 0.506 off
3000 walks: at most 0.070 off
```

### Rules

- Every walk has at least one room. The rooms are numbered from 0.
- `watched_values` gives no warning for a room that was never entered.
- `P` and `R` are not changed.

### Hints

<details>
<summary>Hint 1: an equation for all rooms at once</summary>

Bring $\gamma P V$ to the other side. $V$ appears twice there. What stands in front of it? `np.linalg.solve` finds $V$.

</details>

<details>
<summary>Hint 2: all sums of a walk in one pass</summary>

Go through the walk from its end and keep the discounted sum. If you write it down for the room each time, which visit is the one that is left at the end?

</details>

## Theory

### Where the equation comes from

The value of a room is the reward there, plus the discounted value of where one goes next, on average:

$$V(s) = R(s) + \gamma \sum_t P(s, t)\, V(t)$$

This is the *Bellman equation* for a fixed habit. There is one for each room, with as many unknowns. $1 - \gamma P$ can always be inverted for $\gamma < 1$, because $P$ never makes a vector larger in its largest entry.

### Knowing and watching

The exact way needs the whole table $P$, and the work grows with the third power of the number of rooms. For chess, there are more positions than atoms on earth. Watching needs no table at all: one only has to be able to play. Its error falls with the root of the number of walks, and it is large for rooms that are seldom entered.

## Explanation

Only the *first* visit of a room in each walk is used. The sums from the first and from a second visit of the same walk overlap, so they are not independent. Using all visits also works, with an error that disappears for many walks.

A walk that is cut off is a little wrong: the rewards after its end are missing. With $\gamma = 0.9$ and 60 steps, what is missing counts $0.9^{60} = 0.002$ times.

There is a third way, between the two. One learns from every single step, by comparing a guess with the [next guess](research-gae-td-residuals).

## Afterwards

<details>
<summary>What is the value of a state for a fixed way of acting?</summary>

The discounted sum of all rewards from there on, averaged over everything that can happen. It equals the reward now plus gamma times the mean value of the next state.

</details>

<details>
<summary>How can one find the values of states without knowing the probabilities?</summary>

By playing many times and averaging the discounted sums that followed the first visit of each state.

</details>
