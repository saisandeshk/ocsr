---
name: shape-finite-topology
title: Near, without a distance (open sets on a few points)
tags: [topology, sets, graphs]
difficulty: Advanced
---

## Statement

The definition of a continuous function speaks of distances: small changes in, small changes out. But many of its theorems need no distance. It is enough to know which sets are *open*, that is, which sets contain with each point also everything that is close to it. With a handful of points one can write down all open sets, and a program can check the definitions word for word.

The points are $0, 1, \dots, n - 1$. A *topology* is a collection of sets of points, called open, with three properties: the empty set and the whole set are open, the union of open sets is open, and the intersection of two open sets is open. Write three functions. A collection of open sets is a list of `frozenset`.

- `is_topology(n, opens)` returns `True` if the collection has the three properties.
- `is_continuous(f, opens, targets)` gets a function between two such spaces as a list: the point $x$ goes to `f[x]`. It returns `True` if for each open set $T$ of the second space the set of all $x$ with $f(x) \in T$ is open in the first.
- `pieces(n, opens)` returns the *connected* pieces as a list of sets. Two points lie in different pieces if and only if one can cut the space between them: there is a set that contains exactly one of the two, and both this set and its complement are open.

### Example

Two spaces with three points. In the first one, 0 and 2 are both close to 1, and it is all in one piece. In the second one, the point 2 lies apart.

```python
def sets(*lists):
    return [frozenset(x) for x in lists]
path = sets([], [0], [2], [0, 2], [0, 1, 2])
apart = sets([], [0], [0, 1], [2], [0, 2], [0, 1, 2])
print(is_topology(3, path), is_topology(3, sets([], [0], [1], [0, 1, 2])))
print(sorted(map(sorted, pieces(3, path))), sorted(map(sorted, pieces(3, apart))))
print(is_continuous([0, 0, 2], path, apart), is_continuous([0, 1, 0], path, apart))
```

```text output
True False
[[0, 1, 2]] [[0, 1], [2]]
False True
```

### Rules

- The sets in a collection may come in any order, but none comes twice. All of them contain only points from 0 to $n - 1$, and $n$ is between 1 and 12.
- `is_continuous` and `pieces` get collections that are topologies. `f` has one entry for each point of the first space.
- `pieces` returns each point in exactly one set. The order of the sets does not matter, and `set` or `frozenset` are both accepted.
- A collection with 2000 sets takes less than two seconds in `pieces` and in `is_continuous`.

### Hints

<details>
<summary>Hint 1: unions of many sets</summary>

The definition speaks of the union of any number of open sets. Here there are only finitely many of them. Why is it enough to check two at a time?

</details>

<details>
<summary>Hint 2: sets that are open twice</summary>

A set is a clean cut if it and its complement are open. Collect all of these. When do two points lie on the same side of every cut?

</details>

## Theory

### What a distance was needed for

In a space with a distance, a set is open if around each of its points there is a small ball that lies in the set. Now let $f$ be continuous in the old sense: for each $\varepsilon$ there is a $\delta$. If $T$ is open and $f(x) \in T$, then a ball with some radius $\varepsilon$ around $f(x)$ lies in $T$. All points closer to $x$ than $\delta$ land in it. So with $x$, a whole ball around $x$ is in the preimage, and the preimage is open. The other way: take the ball around $f(x)$ with the radius $\varepsilon$ as $T$. Its preimage is open and contains $x$, so it contains a ball around $x$, and its radius is the $\delta$. The two definitions say the same, but the second one does not mention a distance any more.

### A theorem in two lines

*A continuous function carries a space in one piece to a set in one piece.* Suppose the image could be cut by an open $T$ with an open complement. Then the preimages of both are open, they are complements of each other, and neither of them is empty. So the first space could be cut too.

For the real line, whose intervals are in one piece, this is the intermediate value theorem. A continuous function on an interval that takes the values $-1$ and $1$ cannot jump over 0.

### Few points

With finitely many points, the intersection of all open sets around $x$ is itself open. Call it $U_x$. It is the closest neighborhood of $x$, and a set is open exactly if it contains $U_x$ with each of its points. So the $U_x$ say everything. In `path` one has $U_1 = \{0, 1, 2\}$ and $U_0 = \{0\}$: the point 0 is close to 1, but 1 is not close to 0. In a space with a distance this cannot happen.

## Explanation

In the last line of the example, `[0, 1, 0]` takes the path to $0, 1, 0$. The set $\{0\}$ is open in the target, and its preimage $\{0, 2\}$ is open too. All other preimages are open as well, so the function is continuous. The first function sends 2 to a point that lies apart, and it is not continuous. By the theorem it cannot be.

`pieces` compares, for each point, the list of the cuts that contain it. Points with the same list lie in one piece.

There are 4 topologies on two points, 29 on three, and 355 on four. No formula for these numbers is known. Such spaces are more than toys: a picture on a screen can be seen as a finite space, in which the lines between the pixels are points of their own, and then a closed curve cuts the picture into exactly two pieces.

## Afterwards

<details>
<summary>When is a function between two spaces continuous, if there is no distance?</summary>

If the preimage of every open set is open.

</details>

<details>
<summary>When is a space connected?</summary>

If only the empty set and the whole space are open together with their complement. So one cannot cut it into two open parts.

</details>

<details>
<summary>Why is the intermediate value theorem a statement about connected sets?</summary>

An interval is connected, and a continuous function carries connected sets to connected sets. A connected set of real numbers that contains −1 and 1 also contains 0.

</details>
