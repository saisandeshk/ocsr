---
name: complexity-sat-to-graph
title: Turn one hard problem into another (NP-completeness by a reduction)
tags: [complexity, reductions, satisfiability]
difficulty: Intermediate
---

## Statement

Nobody knows a fast way to decide whether a list of conditions can be fulfilled all together (*satisfiability*, SAT). Nobody knows one either for the largest group of points in a graph of which no two are connected (*independent set*). The two look unrelated. But the first can be written as a case of the second, and that takes only a moment. So a fast way for graphs would be a fast way for conditions, too.

A condition is a *clause*: a tuple of whole numbers, of which at least one has to come true. The number `3` says "variable 3 is true", and `-3` says "variable 3 is false". The clause `(1, -3)` means "1 is true, or 3 is false". Such numbers are called literals.

Write both directions of the translation.

- `to_graph(clauses)` returns `(n, edges)`. Every literal of every clause becomes a point of its own. The points are numbered from 0, clause after clause, and inside a clause from left to right, so $n$ is the sum of the lengths. `edges` is a set of pairs `(i, j)` with $i < j$. Two points are connected if they stand in the same clause, and also if one says the opposite of the other, wherever they stand.
- `to_assignment(clauses, chosen)` takes a collection of points of which no two are connected, and returns a dictionary from variable to `True` or `False`, so that all literals at these points are true.

With $m$ clauses, all of them can be fulfilled exactly if there are $m$ points without a connection among them. `largest_independent_set(n, edges)` is given.

### Example

First four clauses that can be fulfilled. Then all eight that one can make from three variables: each way to set the variables breaks one of them.

```python
some = [(1, 2), (-1, 3), (-2, -3), (-1, -2)]
n, edges = to_graph(some)
print(n, sorted(edges))
chosen = largest_independent_set(n, edges)
print(sorted(chosen), to_assignment(some, chosen))
every = [(a, 2 * b, 3 * c) for a in (1, -1) for b in (1, -1) for c in (1, -1)]
n, edges = to_graph(every)
print(n, len(edges), len(largest_independent_set(n, edges)))
```

```text output
8 [(0, 1), (0, 2), (0, 6), (1, 4), (1, 7), (2, 3), (3, 5), (4, 5), (6, 7)]
[0, 3, 4, 7] {1: True, 2: False, 3: True}
24 72 7
```

### Rules

- The result of `to_assignment` has every variable that occurs in the clauses, and no other. A variable that no chosen point says anything about is `False`.
- A clause has at least one literal. Clauses may have different lengths, and a clause may contain a literal twice, or a literal and its opposite. Each of them still has a point of its own.
- Without clauses, the graph is `(0, set())` and the assignment `{}`.
- `chosen` may be any collection, in any order.

### Hints

<details>
<summary>Hint 1: a list of points</summary>

Make one list with a pair for each point: the number of its clause, and its literal. The place in this list is the number of the point. Which two questions do you ask about two such pairs?

</details>

<details>
<summary>Hint 2: the way back</summary>

The literal at a chosen point tells you a variable, `abs(literal)`, and its value. Can two chosen points contradict each other?

</details>

## Theory

### Why the two answers are always the same

*From conditions to points.* Suppose the variables can be set so that every clause is fulfilled. Choose one true literal from each clause. These are $m$ points. No two are in the same clause, and no two are opposites, because both are true. So none are connected.

*From points to conditions.* Suppose there are $m$ points without a connection. Points of the same clause are connected, so each clause has one of them. Opposites are connected, so they do not contradict each other, and all these literals can be made true at the same time. Then each clause has a true literal.

One needs both parts. With the first one alone, the graph could have $m$ such points even when the conditions contradict each other.

The same argument works for fewer points: the largest group has exactly as many points as clauses that can be fulfilled together. For the eight clauses of the example, that is seven.

### In which direction does it prove something?

SAT was translated into the graph problem. So whoever solves the graph problem fast solves SAT fast. This shows that the graph problem is *at least as hard* as SAT. To show that a new problem is hard, translate a hard one *into* it. The other direction only shows that the new problem can be solved with a tool for the hard one.

A problem is *NP-complete* if a proposed answer can be checked fast, and every other problem with this property can be translated into it. SAT was the first one that was proved to be so, by Cook in 1971 and Levin in 1973. With translations like this one, thousands of others followed.

## Explanation

The work of a reduction is in its *gadgets*: small pieces of the new problem that behave like a piece of the old one. Here a clause becomes a group in which all are connected, which means "choose at most one", and a contradiction becomes an edge.

The translation has to be fast itself, and its result must not be much larger. With $n$ literals, there are at most $n(n-1)/2$ edges. If the translation solved the conditions on the way, it would prove nothing.

The most frequent mistake is the wrong direction. The second is to forget the edges between clauses: without them, one could choose "1 is true" here and "1 is false" there.

In practice, one goes the other way. SAT solvers have become so good that people translate timetables, puzzles and [circuits](complexity-circuit-to-sat) into conditions and let the solver work.

## Afterwards

<details>
<summary>You want to show that a new problem is hard. What do you translate into what?</summary>

A problem that is known to be hard into the new one. Then a fast method for the new one would solve the hard one as well.

</details>

<details>
<summary>What has to be proved about a reduction?</summary>

That the answers agree in both directions: yes there means yes here, and yes here means yes there. And that the translation is fast.

</details>

<details>
<summary>How does a clause become a piece of a graph in the independent set problem?</summary>

Its literals become points that are all connected, so that at most one of them is chosen. Edges between opposite literals make sure that the choices do not contradict each other.

</details>
