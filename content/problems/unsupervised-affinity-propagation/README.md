---
name: unsupervised-affinity-propagation
title: An election by letter (affinity propagation)
tags: [clustering, message-passing]
difficulty: Advanced
---

## Statement

A group shall choose representatives from among its members. Nobody says how many. Each point writes letters to all others, again and again, and at some moment it is clear who stands for whom. That is *affinity propagation*, and the result is often better than that of [k-medoids](unsupervised-k-medoids), since it does not depend on a start.

$S$ is a table of similarities, $(N, N)$: $S_{ik}$ says how well point $k$ would represent point $i$. For points in space, one takes the negative squared distance. The diagonal $S_{kk}$ is the *preference*: how much point $k$ would like to be a representative at all.

There are two kinds of letters, and both begin with 0.

- The *responsibility* $R_{ik}$ goes from $i$ to $k$: how much better are you for me than the best alternative?

$$R_{ik} = S_{ik} - \max_{j \ne k} (A_{ij} + S_{ij})$$

- The *availability* $A_{ik}$ goes from $k$ back to $i$: how many others support me? Let $P_{ik} = \max(0, R_{ik})$ for $i \ne k$, and $P_{kk} = R_{kk}$.

$$A_{ik} = \min\Big(0,\; \sum_{j \ne i} P_{jk}\Big) \text{ for } i \ne k, \qquad A_{kk} = \sum_{j \ne k} P_{jk}$$

- `responsibilities(S, A)` and `availabilities(R)` return these two tables, $(N, N)$.
- `affinity_propagation(S, damping=0.5, rounds=200)` begins with zeros. In each round it computes the new $R$ from the old $A$, and mixes: `damping` times the old table plus `1 - damping` times the new one. Then it does the same for $A$, with the new $R$. At the end, the representatives are all $k$ with $A_{kk} + R_{kk} > 0$. It returns for each point the number of its representative, $(N,)$: a representative stands for itself, and every other point goes to the representative with the largest $S_{ik}$.

### Example

Nine points in three heaps. The preference decides how many are elected.

```python
x = np.array([0.0, 1.1, 2.0, 10.0, 11.2, 12.5, 30.0, 31.0, 32.3])
for preference in (-0.5, -20.0, -600.0):
    S = -((x[:, None] - x) ** 2)
    np.fill_diagonal(S, preference)
    print(preference, affinity_propagation(S))
```

```text output
-0.5 [0 1 2 3 4 5 6 7 8]
-20.0 [1 1 1 4 4 4 7 7 7]
-600.0 [3 3 3 3 3 3 7 7 7]
```

### Rules

- `damping` lies from 0.5 to below 1. $N \ge 2$.
- If nobody is elected, return an array of $-1$.
- Of representatives with the same similarity, the one with the smallest number wins.
- No loops over the points. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the best alternative</summary>

For almost all $k$, the largest value of the row is the best alternative. Only for the largest itself is it the second largest. So one needs two numbers for each row.

</details>

<details>
<summary>Hint 2: sums without one or two members</summary>

Add up each column of $P$ once. The sum without $i$ is this total minus $P_{ik}$. On the diagonal the rule is the same, and the $\min$ is left out.

</details>

## Theory

### What is being maximized

The election looks for the set of representatives with the largest *total similarity*: the sum of the similarities of all points to their representatives, plus the preferences of the representatives themselves. Trying all sets is impossible, as there are $2^N$. The letters are a method for problems of this kind, called *message passing*. Each letter sums up what one side of the network has found so far.

### Read the letters

At the beginning all $A$ are 0. A point says to its nearest neighbor: "you are better than the next one by so much", and to all others something negative. Whoever gets many positive letters has a large sum, and can write back 0, "I am available". Whoever gets none must write back a negative number, their own unwillingness, $R_{kk}$. This lowers $A + S$ for them in the next round, and their voters turn to others.

### What the damping is for

If two points are equally good representatives for each other, both withdraw at the same time and offer themselves at the same time, forever. Mixing in the old letters breaks this rhythm.

## Explanation

The preference takes the place of the number of groups. It says how much worse the total may become in order to save one representative. The usual first choice is the median of all similarities. With a preference near 0, everybody stands for themselves, and with a very low one there is a single group.

A number that grows with the squares of the units is hard to guess, and that is the main reason why the method is not used more. It has the advantage that the similarities need not be symmetric, and need not be distances at all: "how many of my questions can document $k$ answer?" is allowed.

The letters fill two tables of $N^2$ numbers, in each of some hundred rounds. For more than ten thousand points this is too much.

The letters do not promise the best set. For eight random points, they found it in 28 of 40 tries, and something a little worse in the others. And they cannot cope with exact ties. For the numbers 0, 1 and 2 with a preference of $-1$, several sets are equally good, and the election comes to nothing. `AffinityPropagation` in scikit-learn adds tiny random numbers to the similarities for this reason. It stops when the representatives have not changed for 15 rounds, and warns if this never happens.

## Afterwards

<details>
<summary>What decides how many representatives affinity propagation elects?</summary>

The preference, the entries on the diagonal of the similarities. The higher it is, the more there are.

</details>

<details>
<summary>What do the two kinds of letters say?</summary>

From a point to a candidate: how much better you are for me than the best other one. Back: how much support I have from others.

</details>

<details>
<summary>Why are old and new letters mixed?</summary>

Otherwise two equally good candidates can withdraw and come forward at the same time, forever.

</details>
