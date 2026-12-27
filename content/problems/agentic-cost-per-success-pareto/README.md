---
name: agentic-cost-per-success-pareto
title: "Cheap or good: which agents are worth a look?"
tags: [agents, evaluation, cost]
difficulty: Intermediate
---

## Statement

You have tried twelve versions of an agent: small and large models, few and many steps. Each one has a cost and a success rate. Which one is the best is a question of taste, but some are out at once, because another version is at least as good in both and better in one. What remains is the Pareto front.

```text
success
   │              C
   │        B
   │              x   ◀ B is cheaper and better
   │   A
   │     x            ◀ A is cheaper and better
   └────────────────── cost
```

- `cost_per_success(costs, successes)` takes the cost of each run and whether it succeeded. It returns what one success has cost, a `float`. Failed runs cost money too. Without any success it is infinite.
- `pareto_front(points)` takes a list of `(cost, rate)`, one for each version, and returns the indices of those that no other one beats, in rising order. A version is beaten if another one costs at most as much, succeeds at least as often, and is strictly better in one of the two.

### Example

Every run of the small agent costs a third of the large one's. It fails more often, and one success still costs less than half.

```python
small = cost_per_success([0.1] * 6, [True, False, True, True, False, True])
large = cost_per_success([0.3] * 6, [True] * 5 + [False])
print(round(small, 3), round(large, 3))
versions = [(1.0, 0.4), (3.0, 0.7), (2.0, 0.35), (5.0, 0.8), (5.0, 0.7)]
print(pareto_front(versions))
```

```text output
0.15 0.36
[0, 1, 3]
```

### Rules

- Two versions with the same cost and the same rate do not beat each other. Both stay, or both go.
- The points come in any order, and stay as they were.

### Hints

<details>
<summary>Hint 1: what the money was spent on</summary>

You pay for six runs and get four results. What do you divide by what?

</details>

<details>
<summary>Hint 2: walk from cheap to expensive</summary>

Sort by cost. When you come to a version, all cheaper ones are behind you. What must it have to be worth more money?

</details>

<details>
<summary>Hint 3: the same cost</summary>

Among versions with equal cost, which one should come first in the sorted order? And what do you do with a second one that is exactly equal?

</details>

## Explanation

The cost of a success is all the money divided by the number of successes. The mean cost of the successful runs alone would hide the failures, and an agent that fails nine times cheaply and then succeeds once would look great.

The definition of the front compares every pair, and for a handful of versions that is fine. Sorted by cost, and by falling rate within the same cost, one walk is enough: a version stays if it has a higher rate than the last one that stayed. Everything before it is cheaper or equal, so the rate is the only thing by which it can win. The best rate so far is the rate of the last one that stayed, because rates only rise along the front.

Equal points need an extra question, or the second twin would be thrown out although nobody beats it.

The front does not say which version to take. For that you have to say what a failure costs. If a failed run costs 5 more in repair work, add it to the cost and look at the cost per success again. Then the front often shrinks to a single point.

A second trap is noise. With twenty runs per version, a rate can be off by 0.2, and a version is on the front by luck. The [interval](agentic-success-rate-confidence-interval) belongs into the picture.

## Afterwards

<details>
<summary>How do you compute what a success costs?</summary>

The cost of all runs, failed ones included, divided by the number of successes.

</details>

<details>
<summary>When is a version not on the Pareto front?</summary>

If another one is at least as cheap and at least as good, and better in one of the two.

</details>

<details>
<summary>How do you find the front without comparing all pairs?</summary>

Sort by cost and walk up. A version stays if its rate is higher than that of everything cheaper.

</details>
