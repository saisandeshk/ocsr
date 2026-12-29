---
name: approx-tour-bound
title: No round trip can be much shorter, and here is the proof (Held-Karp bound)
tags: [approximation, graphs, relaxation]
difficulty: Advanced
---

## Statement

A driver has to visit 100 places and come back to the start. There are more round trips than atoms in the universe, and yet a simple method finds a rather good one. How good? Nobody knows the shortest one. But one can prove that every round trip has *at least* a certain length, and compare.

The idea is to solve a problem with weaker rules. A round trip has two properties: all places are connected, and each has exactly two roads. Drop the second one. What is left is a *one-tree*: the shortest tree that connects the places 1 to $n - 1$, and in addition the two shortest roads from place 0. Every round trip is of this shape, too. So the shortest one-tree is no longer than the shortest round trip.

The first bound is weak: some places of the tree have one road and others have four. So one charges a toll. Give each place $i$ a number $\pi_i$, and make each road from $i$ to $j$ longer by $\pi_i + \pi_j$. Every round trip gets longer by the same amount, $2 \sum_i \pi_i$, since it has two roads at each place. The shortest one-tree changes, though. With $L(\pi)$ as its length with the tolls,

$$L(\pi) - 2 \sum_i \pi_i \;\le\; \text{length of every round trip}$$

for all tolls $\pi$, also negative ones. Write

- `one_tree(dist)`: `(length, degree)` of the shortest one-tree for a symmetric matrix `dist` of shape $(n, n)$. `degree` is an array of shape $(n,)$ with the number of roads at each place.
- `tour_bound(dist, steps)`: starts with $\pi = 0$. In each of `steps` steps, numbered $k = 0, 1, \dots$, it computes the one-tree for the current tolls and the bound from it. Then it raises the toll where there are too many roads and lowers it where there are too few:

$$\pi_i \leftarrow \pi_i + t_k\,(\text{degree}_i - 2) \qquad t_k = \frac{L(0)}{2n} \cdot 0.97^k$$

It returns the largest bound of all steps, a float.

`round_trip(dist)` is given. It goes to the nearest place each time, and then replaces pairs of roads as long as that makes the trip shorter.

### Example

80 random places in a square.

```python
places = np.random.default_rng(2).random((80, 2))
dist = np.linalg.norm(places[:, None] - places, axis=2)
trip = round_trip(dist)
length = dist[trip, np.roll(trip, -1)].sum()
print(round(length, 3), np.bincount(one_tree(dist)[1]))
for steps in (1, 10, 100):
    bound = tour_bound(dist, steps)
    print(steps, round(bound, 3), f"{length / bound - 1:.1%}")
```

```text output
7.274 [ 0 19 43 17  1]
1 6.186 17.6%
10 6.326 15.0%
100 7.091 2.6%
```

The first one-tree has 19 places with one road and 18 with three or more. After one step, the trip could be 17.6% too long. After 100 steps, it is known to be at most 2.6% longer than the best one.

### Rules

- $n \ge 3$. The numbers on the diagonal of `dist` mean nothing and must not be used.
- With tolls, a distance can be negative. The one-tree has to be right for such numbers as well.
- No two sums are equal in the tests of the degrees, so there is only one shortest one-tree.
- `dist` is not changed.

### Hints

<details>
<summary>Hint 1: the shortest tree</summary>

Start with place 1 alone. Again and again, add the place outside that has the shortest road to one inside. For each place outside, keep the length of its shortest road to the inside and where it leads. What changes when a place is added?

</details>

<details>
<summary>Hint 2: place 0</summary>

It takes no part in the tree. At the end, look for the two smallest numbers of `dist[0, 1:]`. Their places are counted from 1.

</details>

<details>
<summary>Hint 3: all tolls at once</summary>

`dist + toll[:, None] + toll` adds the tolls of both ends to each road.

</details>

## Theory

### Why both tricks are allowed

Take away place 0 from a round trip. What remains is a path through all other places, which is a tree. The two roads at place 0 are two of its roads. So a round trip is a one-tree, and the *shortest* one-tree is at most as long.

With tolls, the same holds for the changed distances: $L(\pi)$ is at most the changed length of any round trip, and this is its true length plus $2 \sum \pi_i$. No assumption on the distances is needed, not even that a detour is longer.

### Why the tolls move like this

Consider a fixed one-tree $T$ with the degrees $d_i$. Its contribution to the bound is

$$\text{length}(T) + \sum_i \pi_i d_i - 2 \sum_i \pi_i = \text{length}(T) + \sum_i \pi_i\,(d_i - 2)$$

For fixed $T$, this is linear in $\pi$, and grows fastest in the direction $d - 2$. The bound is the minimum over all $T$, so it is a concave function with edges, and $d - 2$ is a *subgradient* of it. A step in this direction can also make the bound smaller. That is why the steps have to shrink, and why one keeps the best value.

A one-tree has $n$ roads, so its degrees add up to $2n$. With this rule, the tolls therefore always add up to 0, apart from rounding. The formula for the bound holds for other tolls, too.

If all degrees are 2 at some point, the one-tree is a round trip, and it is the shortest one.

## Explanation

The scheme is worth remembering, since it works for many problems: drop a rule that makes the problem hard, and charge for breaking it. It is called *Lagrangian relaxation*. One side improves a solution, the other a bound, and the gap between them says when one can stop.

For many random places, the best bound of this kind lies about 1% below the shortest round trip. In the example, both sides have a share in the gap: a longer search finds a trip of 7.200, so the one above is 1% too long, and the bound is at most 1.5% too low. For distances in which a detour is never shorter, it is proved that the bound is at least two thirds of the shortest trip.

What goes wrong in practice: place 0 is taken into the tree and has too many roads. Or the diagonal, which is 0, is taken for a very short road. With negative distances, a method that starts with "length 0 means no road" fails, too.

Programs that find the shortest round trip through thousands of places, with proof, use the same bound in the form of a linear program and add further rules to it.

## Afterwards

<details>
<summary>How can one say how good a round trip is without knowing the shortest one?</summary>

Compare it with a lower bound: the best solution of a problem with weaker rules, of which every round trip is a solution too.

</details>

<details>
<summary>Why does a toll at each place not change which round trip is the shortest?</summary>

Every round trip has exactly two roads at each place, so all of them get longer by the same amount, twice the sum of the tolls. Other shapes do not.

</details>

<details>
<summary>In which direction does one change the tolls?</summary>

Up where the one-tree has more than two roads, down where it has only one. That drives it toward the shape of a round trip.

</details>
