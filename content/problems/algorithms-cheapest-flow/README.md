---
name: algorithms-cheapest-flow
title: The cheapest way to send everything, with a proof (min-cost flow)
tags: [graphs, flows, optimization]
difficulty: Mastery
---

## Statement

Twenty trucks have to go from the factories to the shops. Each road has room for a few and has a toll. Which roads do they take, so that all arrive and the bill is as small as possible? The same question decides which job runs on which machine and which driver takes which passenger. A solution is a list of numbers. The interesting part is that it comes with a list of prices, with which anybody can check in a moment that no better solution exists.

An edge is `(u, v, capacity, cost)`: up to `capacity` units can go from `u` to `v`, and each one costs `cost`. A *flow* is a list with the number of units on each edge. The *residual graph* of a flow shows what can still be changed: an edge from `u` to `v` with the cost $c$ if the edge is not full, and one from `v` to `u` with the cost $-c$ if something flows on it, which can be taken back.

Write three functions. The nodes are 0 to `n - 1`.

- `prices(n, edges, flow)` returns a list $p$ of numbers such that $p_v \le p_u + c$ holds for each residual edge from $u$ to $v$ with the cost $c$. If there is a circle of residual edges with a negative total cost, no such list exists, and the result is `None`.
- `cheapest(n, edges, source, sink, amount)` returns a flow that brings `amount` units from the source to the sink at the lowest total cost, or `None` if so many do not fit.
- `assign(costs)`: `costs[i][j]` is what worker `i` asks for job `j`. Everyone gets one job. It returns a list with the job of each worker, such that the total is as small as possible.

### Example

One unit from node 0 to node 3 takes the path 0, 1, 2, 3 and costs 3. For two units, the best answer does not contain this path at all. The flow in the third line brings one unit too, but by a dearer way, and so it has no prices.

```python
edges = [(0, 1, 1, 1), (0, 2, 1, 5), (1, 2, 1, 1), (1, 3, 1, 5), (2, 3, 1, 1)]
for amount in (1, 2):
    flow = cheapest(4, edges, 0, 3, amount)
    print(flow, sum(f * e[3] for f, e in zip(flow, edges)), prices(4, edges, flow))
print(prices(4, edges, [0, 1, 0, 0, 1]))
print(assign([[4, 1, 3], [2, 0, 5], [3, 2, 2]]))
```

```text output
[1, 0, 1, 0, 1] 3 [-3, -2, -1, 0]
[1, 1, 0, 1, 1] 12 [-9, -5, -4, 0]
None
[1, 0, 2]
```

### Rules

- `prices` returns this list: $p_v$ is the smallest cost of any path in the residual graph that ends in $v$ and begins anywhere, where the path without an edge costs 0. So no number in it is positive.
- `flow` in `prices` can be any list with a number from 0 to the capacity for each edge. A number outside of that raises a `ValueError`.
- All capacities, costs and amounts are integers. Costs are 0 or more in `cheapest`, and may be negative in `assign`. There can be several edges between two nodes, and edges in both directions.
- If several flows have the lowest cost, any of them is right, and so is any best assignment. A flow has integers from 0 to the capacity, and in each node other than source and sink, as much goes in as comes out.
- Source and sink are different. `amount` can be 0. `costs` is a square, and it can be empty.
- 60 workers and jobs have to be possible in a second.

### Hints

<details>
<summary>Hint 1: prices are shortest paths</summary>

Start with 0 everywhere. As long as a residual edge breaks the condition, lower the number at its end. That is the algorithm of Bellman and Ford. After how many rounds does it have to be quiet, if there is no negative circle?

</details>

<details>
<summary>Hint 2: one path after the other</summary>

Begin with no flow. Find the cheapest path from the source to the sink in the residual graph, send as much as fits, and repeat. Paths may go backward over an edge: then a unit that was sent before takes another way.

</details>

<details>
<summary>Hint 3: workers and jobs as a flow</summary>

Give every worker and every job a node, add a source and a sink, and think about the capacities. If a cost is negative, add the same number to all of them. Why does this not change which assignment is best?

</details>

## Theory

### Why the prices are a proof

Think of $p_v$ as the price of one unit at the place $v$. The condition says that no trader can make a profit: buying in $u$, driving to $v$ for $c$ and selling there gives nothing. Now take any other flow with the same amount. The difference between the two flows consists of circles in the residual graph. Around a circle the prices cancel, so

$$\sum_{\text{circle}} c \;\ge\; \sum_{\text{circle}} (p_v - p_u) = 0$$

No circle makes the flow cheaper, so it is the best one. Whoever wants to check the answer only has to look once at each edge. He does not have to know how it was found.

### Why the cheapest path is always right

Start with a flow that is the cheapest for its amount, so there is no negative circle. Send more along the cheapest path, which has the distances $d$. The new residual edges are the reversed edges of this path, and there $d_v = d_u + c$ holds exactly, so the reversed edge with $-c$ fulfills the condition too. So $d$ is a list of prices for the new flow, and this is the cheapest one for its larger amount.

## Explanation

The backward edges are the heart of it. In the example the first unit takes the path 0, 1, 2, 3. The second one goes 0, 2, then *backward* over the edge from 1 to 2, and on to 3. After it, nothing flows between 1 and 2, and both units have changed their minds.

`assign` could try all orders of the jobs, and with 60 workers that would be more than $10^{81}$. As a flow it is a matter of 60 paths. Nothing said that a worker cannot be split into halves. The flow does not do it because every path carries a whole number, and this is a property of flows that most optimization problems do not have.

The prices have a meaning too. For workers and jobs they say how much a job is worth. If one job disappeared, the total would change by an amount that you can read from them.

With costs of 0 or more, each search can be made faster: use the prices of the last round to make all residual costs 0 or more, and then the algorithm of Dijkstra finds the path. Libraries like SciPy's `linear_sum_assignment` do that with arrays and solve thousands of workers in a second.

## Afterwards

<details>
<summary>How can you see that a flow is the cheapest one, without solving the problem again?</summary>

By prices for the nodes. If no residual edge from u to v has a cost below the difference of the prices of v and u, there is no negative circle, and nothing can be improved.

</details>

<details>
<summary>What does an edge backward in the residual graph mean?</summary>

A unit that flows there can be taken back. Its cost comes back too, so the backward edge has the negative cost.

</details>

<details>
<summary>How does an assignment of workers to jobs become a flow?</summary>

One unit goes from the source to each worker, from a worker to a job at its cost, and from each job to the sink, all with capacity 1.

</details>
