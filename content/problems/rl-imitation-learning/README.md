---
name: rl-imitation-learning
title: Copy the driver, and end up in the ditch (imitation, DAgger)
tags: [reinforcement-learning, imitation]
difficulty: Intermediate
---

## Statement

The shortest way to a program that drives: record a good driver, and learn to do in each situation what the driver did. This is called *behavior cloning*, and it fails in a way that one does not expect. A good driver is always in the middle of the lane. So the recording does not show what to do near the edge. The student makes a small mistake, comes to a place that the driver has never been at, does something there that nobody has taught, and from there it gets worse.

The remedy is called *DAgger*. Let the *student* drive, and have the expert say for each place where it came to what should have been done there. Add this to the examples, learn again, and repeat. So the examples come from the places that the student gets to, and not from those that the expert gets to.

A place is a whole number: how far the car is from the middle, from -3 to 3. An action is -1, 0 or 1. A policy is a dictionary from place to action, and at a place that is not in it the car goes straight on, with the action 0.

Write two functions.

- `clone(examples)` makes a policy from a list of pairs `(place, action)`: for each place that occurs, the most frequent action. Of equally frequent ones, take the smallest.
- `dagger(expert, record, rounds)` returns the policy after so many rounds. `expert(place)` returns the right action. `record(policy)` lets a policy drive and returns the list of the places that it came to. For the first drive, `record` gets the string `"expert"`, and the places are those of a drive by the expert. Each further round records a drive of the student as it is by then. After each drive, a pair `(place, expert(place))` for each place is added to all examples so far, and the policy is learned anew from all of them.

### Example

`expert`, `record` and `crashes` are given. The student's hand slips in one of five steps, that of the expert never does.

```python
random.seed(0)
for rounds in (0, 2, 5, 30):
    policy = dagger(expert, record, rounds)
    print(f"{rounds} rounds: knows {sorted(policy)},"
          f" crashes in {crashes(policy)} of 1000 drives")
```

```text output
0 rounds: knows [-1, 0, 1], crashes in 474 of 1000 drives
2 rounds: knows [-3, -2, -1, 0, 1], crashes in 255 of 1000 drives
5 rounds: knows [-3, -2, -1, 0, 1, 2, 3], crashes in 7 of 1000 drives
30 rounds: knows [-3, -2, -1, 0, 1, 2, 3], crashes in 5 of 1000 drives
```

### Rules

- With `rounds = 0`, there is only the drive of the expert. `record` is called `rounds + 1` times.
- The same place can come up many times in a recording, and each time counts as an example.

### Hints

<details>
<summary>Hint 1: count first</summary>

A `Counter` for each place says how often each action was seen there. The largest count wins, and among those the smallest action: `max` with a key that is a pair can say both.

</details>

<details>
<summary>Hint 2: who drives, and who says what is right</summary>

The places come from `record(policy)`, the actions from `expert`. What the student has done at these places is not used at all.

</details>

## Theory

### Mistakes that add up

Suppose the student does the wrong thing in a share $\varepsilon$ of the steps, as long as it is at places that it knows. In ordinary learning, that would make $\varepsilon T$ mistakes in $T$ steps. Here, a single mistake can bring it to places that it does not know, and there it is wrong for the rest of the way. A mistake at step $t$ costs up to $T - t$ steps, and together this is about $\varepsilon T^2 / 2$. A drive that is ten times as long has a hundred times as many mistakes.

The reason is that the student chooses its own test. In all other tasks, the test data come from the same source as the training data. Here they depend on what the student does.

With the places of the student among the examples, training and test come from the same source again, and the mistakes grow with $T$ only.

## Explanation

After the drive of the expert, the student knows three places and crashes in nearly half of its drives. The places further out come up seldom, so it takes some rounds until it has been at all of them. After that, hardly anything happens. In the middle of the lane it drives as it did from the beginning. What it has learned is how to get back there.

DAgger needs an expert who can be asked again and again, about situations that they would never have got into. For people this is tiring, and in a real car dangerous. So one looks for other ways: cameras that look to the left and right, with the matching correction, make it look as if the car had been at the edge. Or one adds noise while the expert drives.

Language models have the same problem. They learn from texts that people have written, and then go on from their own words. After a strange sentence, they are at a place that no text has shown them. Training with [rewards for what the model itself writes](rl-alignment-grpo-group-relative-advantage) is one answer to it.

## Afterwards

<details>
<summary>Why does a program that copies a good driver end up in the ditch?</summary>

The good driver never shows what to do near the edge. A small mistake brings the program there, and at places that it does not know it makes further mistakes.

</details>

<details>
<summary>What does DAgger do differently?</summary>

The student drives, and the expert says what would have been right at the places that it came to. So the examples come from where the student really gets to.

</details>
