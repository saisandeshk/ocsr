---
name: algorithms-blossoms
title: As many pairs as possible within one group (Edmonds' blossoms)
tags: [graphs, matching, duality]
difficulty: Mastery
---

## Statement

Somebody needs a kidney, and a relative would give one, but the two do not match. Another family has the same problem, and across the two families it fits. So they swap. A hospital with a list of such families wants as many swaps as possible, and each family can take part in one. With [people and tasks](algorithms-matching-cover) there are two sides. Here everybody can be paired with anybody, and that makes it much harder. For a long time nobody knew a fast method. Jack Edmonds found one in 1965.

`near` is a list with one entry for each vertex: `near[v]` is the list of its neighbors, as numbers from 0. A matching is a list `partner` with one entry for each vertex: the number of its partner, which is one of its neighbors, or `None`. Write three functions.

- `odd_parts(near, out)`: take the vertices in the set `out` away, with all their edges. The rest falls into connected parts. The function returns how many of them have an odd number of vertices.
- `largest_matching(near)` returns a matching with as many pairs as possible.
- `bottleneck(near, partner)` takes such a largest matching and returns the proof, a set `out` of vertices with

$$\text{odd parts without \texttt{out}} \;-\; \text{size of \texttt{out}} \;=\; \text{number of vertices without a partner}$$

Why is this a proof? In a part of odd size, not all can be paired among themselves. One is left over, and it needs a partner from `out`. If there are 5 odd parts and 2 vertices in `out`, at least 3 vertices stay alone, in every matching.

### Example

First a small graph, in which 1 is paired with 2 and 3 with 4 at the beginning. The only way to a third pair leads around the triangle 2, 3, 4. Then three triangles that hang on one vertex, and 1,000 families with about 1,500 possible swaps.

```python
def graph(n, edges):
    near = [[] for _ in range(n)]
    for v, w in edges:
        near[v].append(w)
        near[w].append(v)
    return near

print(largest_matching(graph(6, [(1, 2), (3, 4), (0, 1), (2, 3), (2, 4), (3, 5)])))

near = graph(10, [(0, 1), (1, 2), (2, 3), (3, 1), (0, 4), (4, 5), (5, 6), (6, 4),
                  (0, 7), (7, 8), (8, 9), (9, 7)])
partner = largest_matching(near)
print(partner.count(None), "alone, because of", bottleneck(near, partner))

rng = np.random.default_rng(0)
swaps = [sorted(rng.choice(1000, 2, replace=False).tolist()) for _ in range(1500)]
near = graph(1000, sorted(set(map(tuple, swaps))))
partner = largest_matching(near)
out = bottleneck(near, partner)
odd = odd_parts(near, out)
print(partner.count(None), "alone,", odd, "odd parts,", len(out), "out")
```

```text output
[1, 0, 4, 5, 2, 3]
2 alone, because of {0}
68 alone, 121 odd parts, 53 out
```

So there are 466 swaps. Whoever goes through the 1,000 families and gives each the first free partner gets 393.

### Rules

- Any largest matching will do, and any set `out` for which the equation holds. If everybody has a partner, that can be the empty set.
- If `w` is in `near[v]`, then `v` is in `near[w]`. No vertex is its own neighbor, and none stands twice in a list. `near[v]` can be empty, and so can `near`.
- `bottleneck` has to work for every largest matching, not only for those of your own function.
- Graphs with 300 vertices and up to 700 edges are tested, three of them in less than 10 seconds together.
- `near` and `partner` are not changed.

### Hints

<details>
<summary>Hint 1: the ways from those who are alone</summary>

As with two sides, one looks for a path from one vertex without a partner to another one, on which every second edge belongs to the matching. Swapping the edges on it gives one more pair.

Start from all vertices without a partner at once and call them *even*. From an even vertex, any edge leads on: to an unseen vertex, which becomes *odd*, and from there there is only one way, to its partner, which becomes even. What does it mean if an edge joins two even vertices from two different starts?

</details>

<details>
<summary>Hint 2: two even vertices from the same start</summary>

Their two ways and the edge between them form a circle of odd length. Go around it the other way, and every odd vertex on it can be reached as an even one. So all of them are even now, and the search can go on from each of them.

Treat the circle as one single vertex from then on: give each vertex a `base`, at first itself. After a circle was found, everything in it has the base where the two ways meet. An edge between two vertices with the same base is of no use.

</details>

<details>
<summary>Hint 3: the way back through a circle</summary>

Each odd vertex remembers in `back` the even one from which it was found. The way from an even vertex to its start is then: to the partner, to the `back` of the partner, and again. For an odd vertex on the circle that has become even, this way has to lead around the circle. So its partner, which was even already, needs a `back` as well: the next vertex on the circle in the other direction. Write these while you walk down from the edge that closes the circle, once on each side, also over a `back` that is there from a smaller circle.

</details>

<details>
<summary>Hint 4: the proof is what is left</summary>

With a largest matching, the search ends without a path. Look at the vertices that are odd and lie in no circle. What are the neighbors of the even ones?

</details>

## Theory

### Why a circle of odd length is one vertex

With two sides, every vertex can be reached only as even or only as odd, since each step changes the side. A circle of odd length breaks this. Take the circle that belongs to the edge between two even vertices with the same start. It has $2k + 1$ vertices and $k$ pairs, and the vertex where the two ways meet, the base, is not paired inside. If a path comes in at the base, it can leave at *any* other vertex, by going around in the right one of the two directions. If one leaves the circle at the vertex $v$, then the other $2k$ vertices can be paired among themselves.

So for the search, it does not matter where in the circle something happens. Edmonds called the circle a *blossom*, and the way from the start to its base the stem. A blossom can itself be a vertex on the circle of a larger one.

### Why the odd vertices prove it

Say the search ends without a path. Let `out` be the odd vertices that are in no blossom.

- An even vertex, or a blossom, has no neighbor that is even and outside of it, and none that is unseen. Otherwise the search would have gone on. So if `out` is taken away, each even vertex and each blossom is a part by itself. Its size is odd.
- Vertices that were never seen are paired among themselves, so they form parts of even size.
- Each vertex in `out` has its partner among the even vertices and blossoms, each a different one. The even parts without a partner in `out` are those from which the search has started.

So the number of odd parts minus the size of `out` is the number of vertices without a partner. By the argument in the statement, no matching has fewer of them. This shows two things at once: that the matching is the largest, and that such a set always exists. The second one is the formula of Tutte and Berge.

## Explanation

With one search per pair and at most $n/2$ blossoms in a search, each of which renames $n$ vertices, the time is at most about $n^3$. In practice most searches end after a few steps.

The tempting shortcut is to use the search for two sides, with the rule that nobody is asked twice. It finds a matching, often even a largest one. But whether it finds the path in the first example depends on whether vertex 3 or vertex 4 is asked first. Such an error shows up in one of many random graphs, which is why a function that proves its own result is worth so much here.

In the paper of 1965, Edmonds also argued which methods should count as good at all: those whose number of steps grows like a power of the size, not like the number of all possibilities. This is where the class P of [complexity theory](complexity-sat-to-graph) comes from.

Kidney programs began with swaps between two families, which is exactly this problem. Today many also allow rings of three. That sounds like a small change, but it makes the problem NP-hard, and the hospitals use programs for integer optimization.

If the pairs have different values, one wants the most valuable matching. Edmonds solved this as well. The vertices and the blossoms get prices then, as in a [linear program](opt-interior-point).

## Afterwards

<details>
<summary>What goes wrong with the search for more pairs if there are circles of odd length?</summary>

A vertex on such a circle can be reached in two ways, once as an odd and once as an even vertex. Whoever remembers only the first way misses paths.

</details>

<details>
<summary>What is a blossom, and what does one do with it?</summary>

A circle of odd length in which all but one vertex are paired inside. For the rest of the search it counts as a single vertex, since a path that enters at the base can leave it anywhere.

</details>

<details>
<summary>How do you prove that at least 3 vertices have to stay alone?</summary>

Name some vertices without which the graph falls into parts, with 3 more parts of odd size than there are vertices named.

</details>
