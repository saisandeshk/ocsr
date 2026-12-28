---
name: bayes-network-joint-probability
title: The sprinkler was on, so it did not rain (Bayesian network)
tags: [graphical-models, probability, inference]
difficulty: Intermediate
---

## Statement

The grass is wet. Did it rain? Perhaps. Then you see that the sprinkler was on, and rain is suddenly unlikely, although a sprinkler does not chase clouds away. Anybody reasons like this. A *Bayesian network* does it with numbers.

It is a set of variables, each with a list of parents: those on which it depends directly. For each variable there is a table with its probabilities for every combination of values of its parents. The probability that everything is as it is, is a product:

$$P(x_1, \dots, x_n) = \prod_i P(x_i \mid \text{parents of } x_i)$$

The tables are arrays. The first axes are the values of the parents, in the order of the list, and the last axis is the value of the variable itself.

```text
        rain          parents = [[], [0], [1, 0]]
       /    \
sprinkler    |        tables[1][r, s]    = P(sprinkler = s | rain = r)
       \    /         tables[2][s, r, w] = P(wet = w | sprinkler = s, rain = r)
        wet
```

- `joint_probability(x, parents, tables)` returns the product for one complete assignment `x`, a list with a value from 0 for each variable, as a `float`.
- `ask(query, known, parents, tables)` returns the distribution of the variable `query`, given what is known, as an array that adds up to 1. `known` is a dictionary from the numbers of variables to their values. Go through all complete assignments that agree with `known`, and add up their probabilities for each value of `query`.

### Example

The network above, with 0 for no and 1 for yes. How likely is rain?

```python
parents = [[], [0], [1, 0]]
tables = [
    np.array([0.8, 0.2]),
    np.array([[0.6, 0.4], [0.99, 0.01]]),
    np.array([[[1.0, 0.0], [0.2, 0.8]], [[0.1, 0.9], [0.01, 0.99]]]),
]
print(round(joint_probability([1, 0, 1], parents, tables), 4))
for known in ({}, {2: 1}, {2: 1, 1: 1}, {1: 1}):
    print(known, ask(0, known, parents, tables).round(3))
```

```text output
0.1584
{} [0.8 0.2]
{2: 1} [0.642 0.358]
{2: 1, 1: 1} [0.993 0.007]
{1: 1} [0.994 0.006]
```

### Rules

- The variables can have different numbers of values, and may stand in any order: a parent can have a larger number than its child.
- `query` is not in `known`. What is known has a probability above 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: an index out of several numbers</summary>

`table[1, 0, 1]` is the same as `table[(1, 0, 1)]`. So collect the values of the parents and the own value in a tuple.

</details>

<details>
<summary>Hint 2: all assignments</summary>

The number of values of variable $i$ is `tables[i].shape[-1]`. For a known variable there is only one value to try. `itertools.product(*choices)` goes through all combinations of one list for each variable.

</details>

<details>
<summary>Hint 3: from sums to a distribution</summary>

The sums for the values of `query` do not add up to 1, but to the probability of what is known. What is missing?

</details>

## Theory

### Why the product is enough

Any distribution can be written step by step: $P(x_1)\, P(x_2 \mid x_1)\, P(x_3 \mid x_1, x_2) \cdots$ The network claims that most of these conditions can be left out, and only the parents matter. With 30 variables of two values each, a full table has a billion entries. If each one has at most three parents, $30 \cdot 8$ numbers are enough.

### Explaining away

Rain and sprinkler are both causes of the wet grass. Once we know that it is wet, at least one of them must be true. If one turns out to be true, there is no need for the other one any more. So two causes compete, but only if one *knows* the effect.

In the last line, only the sprinkler is known. There, rain is unlikely for another reason: the table says that it is hardly ever turned on when it rains.

## Explanation

The program goes through all assignments, and their number doubles with each unknown variable. For the three of the lawn, that is nothing. For 30, it is a billion. Serious programs sort the sums so that each variable is added up as early as possible, which is called *variable elimination*. On a chain it takes the time from $2^n$ down to $n$, and there it is the [forward algorithm](hmm-forward-likelihood). For networks with many cross connections, even that does not help in general, and one [samples](lda-topic-conditional) instead.

The direction of the arrows need not be that of the question. The tables say how causes lead to effects, and `ask` goes backward from the effect to the cause, as [Bayes' rule](problem-19-bayes-posterior) does.

Explaining away appears wherever people are selected. If a university takes those who are good at sports or at mathematics, sports and mathematics look like opposites among its students, though they are independent outside.

## Afterwards

<details>
<summary>How is the probability of a complete assignment computed in a Bayesian network?</summary>

As the product over all variables of the probability of their value, given the values of their parents.

</details>

<details>
<summary>What is explaining away?</summary>

Two causes of the same effect. If the effect is known, learning that one cause is true makes the other one less likely.

</details>

<details>
<summary>Why can one not ask a large network by going through all assignments?</summary>

Their number doubles with each unknown variable.

</details>
