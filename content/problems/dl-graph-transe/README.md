---
name: dl-graph-transe
title: A relation is a step in space (TransE)
tags: [graphs, embeddings, knowledge-graphs]
difficulty: Intermediate
---

## Statement

A knowledge graph is a list of facts: (Paris, capital of, France), (Seine, flows through, Paris). It is never complete. TransE finds missing facts with one simple idea: each thing is a point, each relation is a step, and a fact $(h, r, t)$ is true if the step $r$ from the point $h$ ends near the point $t$.

Things and relations are numbered. `E`, $(N, D)$, has a point in each row, and `R`, $(M, D)$, has a step in each row. Write three functions:

- `distance(E, R, triples)` returns $\lVert e_h + r_r - e_t \rVert$ for each row $(h, r, t)$ of `triples`, $(n, 3)$. The result is $(n,)$.
- `margin_loss(good, bad, margin)` compares the distances of true facts with those of false ones, both $(n,)$. Each false one should be larger by at least the margin. Return the mean of

$$\max(0,\; \text{margin} + \text{good}_i - \text{bad}_i)$$

- `tail_rank(E, R, triple, known)` asks for the place of the right answer. Replace $t$ in the triple by every thing $c$, and order all of them by distance. The rank is 1, plus the number of candidates that are closer than $t$, plus half the number of those that are equally close. Leave out each $c \neq t$ for which $(h, r, c)$ is in the set `known`, because it is a right answer as well.

`train(triples, N, M)` is there for you and returns `E` and `R`. It uses your `distance`.

### Example

A town of three rows with four places each, A to L. A fact $(h, r, t)$ says that $t$ is one step east of $h$, or one step south. Four of the 17 facts are hidden. Nobody tells the program that there is a map.

```python
east = [(i, 0, i + 1) for i in range(12) if i % 4 < 3]
south = [(i, 1, i + 4) for i in range(8)]
hidden = [(1, 0, 2), (10, 0, 11), (4, 1, 8), (6, 1, 10)]
E, R = train([f for f in east + south if f not in hidden], 12, 2)
name, way = "ABCDEFGHIJKL", ["east", "south"]
for h, r, t in hidden:
    rank = tail_rank(E, R, (h, r, t), set(east + south))
    print(f"one step {way[r]} of {name[h]}: {name[t]} has rank {rank}")
```

```text output
one step east of B: C has rank 1.0
one step east of K: L has rank 1.0
one step south of E: I has rank 1.0
one step south of G: K has rank 1.0
```

### Rules

- `triples` is an array or a list of rows. `known` is a set of tuples `(h, r, t)`.
- `tail_rank` can return a half, such as 2.5. The right answer is never compared with itself.
- The thing $h$ is a candidate like all others.

### Hints

<details>
<summary>Hint 1: all facts at once</summary>

`E[triples[:, 0]]` picks the points of all heads, $(n, D)$.

</details>

<details>
<summary>Hint 2: all candidates at once</summary>

`E[h] + R[r] - E` is $(N, D)$: the way from where the step ends to every thing.

</details>

## Theory

### What a step can do, and what not

Steps can be combined. If $e_a + r = e_b$ and $e_b + s = e_c$, then $e_a + (r + s) = e_c$. In the example, east and then south leads to the same place as south and then east. This is how a hidden fact is found: A and B, A and E, and E and F are given, and then B to F must be the same step as A to E.

Now suppose a relation holds in both directions, such as "is next to". Then $e_a + r = e_b$ and $e_b + r = e_a$. Adding both gives $2r = 0$. For a perfect fit, the step has no length, and all things that are next to each other are at the same point. With a longer step, the two distances add up to at least $2 \lVert r \rVert$, wherever the points are.

And suppose one thing has several answers, as in (Germany, has the city, ?). Then $e_h + r$ should be at the points of all cities at once. A perfect fit puts them all in the same place, and the other relations can no longer tell them apart.

## Explanation

The points start at random. In each round, `train` damages every true fact by replacing one end with a random thing, and pulls and pushes until the true one is closer by the margin. In two dimensions, the 13 known facts are enough to fix the map, up to its direction and size. With eight dimensions, the same facts leave a lot of freedom, and hidden ones are found less often. The original paper also keeps all points at length 1, so that the loss cannot be made small by moving everything far apart.

The rank needs care in two places. The first is `known`. If the question is (Germany, has the city, ?) and the hidden answer is Bonn, then Berlin and Hamburg before it are no mistakes. Without the filter, a model would be punished for being right. The second is ties. If a broken model puts all things at the same point, no candidate is *closer* than the right one. Counting only those would give this model rank 1 for every question. Such a mistake has happened in published results.

Newer methods replace the step by something that can do more: a rotation, for example, which can lead back to the start after two applications, and so can express "is next to".

## Afterwards

<details>
<summary>Why can TransE not represent a relation that holds in both directions?</summary>

From $a + r = b$ and $b + r = a$ follows $2r = 0$. Both facts fit perfectly only if the step is zero, and then both things are the same point.

</details>

<details>
<summary>Why are other right answers left out of the ranking?</summary>

They are true facts. If the model places them before the one that is asked for, it has made no mistake.

</details>

<details>
<summary>Where do the false facts for training come from?</summary>

One end of a true fact is replaced by a random thing. Some of these happen to be true, but in a large graph that is rare.

</details>
