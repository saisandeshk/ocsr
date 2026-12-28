---
name: rl-curiosity-driven
title: A reward for being surprised, and the television that never gets boring (curiosity)
tags: [reinforcement-learning, exploration]
difficulty: Intermediate
---

## Statement

In many worlds, the first reward comes after a thousand right steps. An agent that waits for it learns nothing. So one gives it a reward of its own: how wrong was it about what it would see? Then it goes to places that it does not know yet, and when it has understood them, they become boring, and it moves on.

It works, until somebody puts a television into the maze that shows noise. No one can predict noise. The surprise never ends, and the agent sits in front of it forever. This was tried, and it happened.

The way out is older than the experiment: reward not the error but its *decrease*. Noise is always wrong by the same amount, so there is nothing to be gained from it.

For one place, the agent has a guess of what it will see there, a vector that begins with zeros. At each visit it sees something, notes its error, the mean squared difference between the guess and what it sees, and *then* moves its guess by the share `rate` of the way toward it.

Write three functions.

- `errors(seen, rate)` returns the errors, $(T,)$, for the $T$ visits of one place. `seen` has the shape $(T, D)$.
- `progress(errors, k)` returns how much the error has fallen: the mean of the $k$ errors before the last $k$, minus the mean of the last $k$. With fewer than $2k$ errors it is `math.inf`, so that each place is given a chance.
- `explore(places, visits, rate, k, by)` lets an agent choose `visits` times where to go. `places` is a dictionary from a name to a function that returns what is seen there at the visit number $t$ of this place, counted from 0. The agent goes to the place with the largest reward, the first of several equal ones. With `by="surprise"` the reward of a place is its last error, and `math.inf` if it was never visited. With `by="progress"` it is `progress`. The result is a dictionary from the name to the number of visits.

### Example

An empty wall, a book that takes a while to understand, and a television.

```python
rng = np.random.default_rng(0)
places = {"wall": lambda t: np.zeros(20),
          "book": lambda t: 2 * np.cos(np.arange(20)),
          "tv": lambda t: rng.normal(size=20)}
for by in ("surprise", "progress"):
    print(by, explore(places, 200, rate=0.05, k=5, by=by))
```

```text output
surprise {'wall': 1, 'book': 19, 'tv': 180}
progress {'wall': 10, 'book': 179, 'tv': 11}
```

### Rules

- `progress` gets a list or an array.
- The function of a place is called once for each visit, in order. A few hundred visits should take less than a second.

### Hints

<details>
<summary>Hint 1: first the error, then the learning</summary>

An error that is measured after the guess has moved is too small. The agent would never have been surprised.

</details>

<details>
<summary>Hint 2: what each place has to remember</summary>

Its guess and the list of its errors. The number of visits is the length of the list.

</details>

## Theory

### Two kinds of not knowing

One cannot predict the book *yet*. One can never predict the noise. The error alone does not tell them apart. In the learning of machines they are called *epistemic* and *aleatoric* uncertainty: the first goes away with more data, the second does not.

The decrease of the error sees the difference, since only the first kind decreases. Jürgen Schmidhuber proposed it in 1991, and it fits to how children play: not with what they know, and not with what they cannot understand at all, but with what they are about to understand.

### The price

The decrease can only be measured from many errors at the same place. In a world with a million rooms, no room is seen ten times. So one needs a way to say that two places are alike, or another measure of what is new.

## Explanation

With surprise, the agent looks at the wall once and at the book until it is less wrong about it than the noise, and then only at the television. With progress, it spends most of its time with the book, as long as it still learns from it. The few visits of the television are chance: a decrease that is measured from ten noisy numbers is not exactly 0.

Later work found another trick. *Random network distillation* lets the agent predict the output of a fixed random network. This has no noise in it, so the error falls everywhere with the number of visits, also in front of a television that repeats itself. With it, a program got through the first level of the game "Montezuma's Revenge", in which chance never finds the key.

If the agent predicts what it will see from its own action, it is only curious about what it can influence. That helps, too: a television that nobody can switch is not interesting any more. But if the agent holds the remote control, it is lost again.

## Afterwards

<details>
<summary>Why is the error of a prediction a dangerous reward for curiosity?</summary>

Pure noise can never be predicted, so its error never falls. The agent stays there forever.

</details>

<details>
<summary>What does one reward instead, and why does that help?</summary>

The decrease of the error. It is large where one learns something, and close to 0 both for what is known and for what cannot be learned.

</details>
