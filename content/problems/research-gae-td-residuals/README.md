---
name: research-gae-td-residuals
title: Learn a guess from the next guess
tags: [reinforcement-learning, estimation]
difficulty: Intermediate
---

## Statement

You drive home and expect to need 30 minutes. After ten minutes you stand in a traffic jam and now expect 40 more. You need not wait until you are home to learn something: your first guess was too low, and you know it already. *Temporal difference learning* does this with every step. It corrects a guess by the next one.

A table $V$, $(S,)$, holds a guess for the [worth of each state](rl-expected-value-mdp). After a step from $s$ to $t$ with the reward $r$, the *surprise* is

$$\delta = r + \gamma V(t) - V(s) \qquad\qquad V(s) \leftarrow V(s) + \eta\, \delta$$

After the last step of a game, there is no next state, and $V(t)$ counts as 0.

A game is a list of steps `(s, r)`: the state and the reward that came after it. The next state is that of the next step.

- `surprises(game, V, gamma)` returns $\delta$ for every step of a game, all with the same table $V$, as an array $(T,)$.
- `learn_by_steps(games, start, lr, gamma)` goes through the games and their steps in order, and changes the table after *every* step. Return the table at the end.
- `learn_by_ends(games, start, lr, gamma)` waits for the end of each game. Then it moves every state that was visited towards the [return](rl-compute-discounted-return) from there on: $V(s) \leftarrow V(s) + \eta\,(G_t - V(s))$, for the steps in their order.

### Example

Five places in a row. The game begins in the middle and goes left or right by chance. Falling off the right end gives 1, off the left end 0. The true values are 1/6, 2/6 and so on. How far off are both ways after the same games?

```python
rng, truth = np.random.default_rng(0), np.arange(1, 6) / 6
def game():
    s, steps = 2, []
    while 0 <= s <= 4:
        t = s + rng.choice([-1, 1])
        steps.append((s, 1.0 if t == 5 else 0.0))
        s = t
    return steps

errors = []
for _ in range(100):
    games = [game() for _ in range(100)]
    guess = np.full(5, 0.5)
    errors.append([np.sqrt(np.mean((learn(games, guess, lr, 1.0) - truth) ** 2))
                   for learn, lr in ((learn_by_steps, 0.1), (learn_by_ends, 0.03))])
print("by steps {:.3f}, by ends {:.3f}".format(*np.mean(errors, axis=0)))
many = [game() for _ in range(3000)]
print(learn_by_steps(many, np.full(5, 0.5), lr=0.01, gamma=1.0).round(2))
```

```text output
by steps 0.056, by ends 0.095
[0.19 0.34 0.53 0.66 0.83]
```

### Rules

- `start` is the table at the beginning. It is not changed.
- Every game has at least one step.

### Hints

<details>
<summary>Hint 1: the state after the last one</summary>

For the steps of a game, make a list of the values of the *next* states. What do you put at its end?

</details>

<details>
<summary>Hint 2: a table that changes on the way</summary>

In `learn_by_steps`, the next step already sees the changed table. So `surprises` for the whole game would give other numbers. Go step by step.

</details>

## Theory

### Two ways to a target

Both ways move a guess towards a *target*. By ends, it is the return that really came. It is right on average, but it contains the chance of the whole rest of the game. By steps, the target is $r + \gamma V(t)$. It contains the chance of a single step only, but it leans on a guess that may be wrong.

In the example, learning by steps needs fewer games for the same error. The steps are small pieces of information, and each one helps all states that come before it, as soon as they are visited again.

### Nothing left to learn

If the table holds the true values, every surprise is 0 on average. Single ones are not: a game that ends well is a pleasant surprise. So with a fixed $\eta$, the table keeps trembling around the truth. With an $\eta$ that shrinks, it settles.

## Explanation

The sum of all surprises of a game, each discounted, is the return minus the first guess. In between, every guess is added once and taken off once. That is why one can choose anything between the two ways, by adding up the next few surprises with falling weights. [Generalized advantage estimation](rl-alignment-generalized-advantage-estimation) is this mixture.

In the brains of monkeys, certain cells fire when a drop of juice comes unexpectedly, stay calm when it was expected, and go silent when an expected one does not come. In 1997, their signal was found to follow the formula for $\delta$ closely.

## Afterwards

<details>
<summary>What is the difference between learning from the end of a game and from every step?</summary>

From the end, the target is the real return: right on average, with much chance in it. From a step, it is the reward plus the next guess: little chance, and as wrong as the guess.

</details>

<details>
<summary>What does a surprise of 0 mean in temporal difference learning?</summary>

The reward plus the discounted next guess is exactly what was expected. If that holds on average everywhere, the guesses are right.

</details>
