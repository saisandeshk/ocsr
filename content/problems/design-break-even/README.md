---
name: design-break-even
title: Which design is the cheapest, and until when? (break-even and regret)
tags: [system-design, estimation, geometry]
difficulty: Intermediate
---

## Statement

A small service costs nothing as long as nobody uses it, and a lot for each request. A cluster of your own is the other way round. In between there are more offers, and each of them has somebody who calls it the best. All of them can be right, for different loads. Two questions help with the decision. For which load is each offer the cheapest? And if you do not know the load, with which one can you lose the least?

A plan has a name, a fixed price per month and a price per unit, such as a million requests. With $x$ units it costs `fixed + price * x`. `plans` is a dictionary from the name to the pair `(fixed, price)`.

Write two functions.

- `cheapest(plans)` returns the list of the plans that are the cheapest somewhere, as triples `(name, start, end)` from the smallest load to the largest. The first one starts at 0, each further one where the one before ends, and the last end is `float("inf")`.
- `least_regret(plans, low, high)` is for a load somewhere between `low` and `high`. The *regret* of a plan at the load $x$ is what it costs more than the cheapest one at this load. Return the plan whose *largest* regret over the whole range is the smallest, together with this regret.

### Example

```python
plans = {
    "functions": (0, 20),
    "containers": (300, 8),
    "machines": (1600, 5),
    "own cluster": (3000, 1),
}
for name, start, end in cheapest(plans):
    print(f"{name:12}{start:6.0f}{end:6.0f}")
print(least_regret(plans, 10, 800))
print(least_regret(plans, 10, 400))
```

```text output
functions        0    25
containers      25   386
own cluster    386   inf
('machines', 1800)
('containers', 180)
```

The machines are not in the list: they are never the cheapest, for no load at all. And yet, if the load is somewhere between 10 and 800, they are the choice with which one can lose the least.

### Rules

- Each plan has another price per unit. Fixed prices and prices per unit are at least 0.
- A plan that is the cheapest only at a single point, together with others, is not in the list. The same holds for one that would only have a range from 0 to 0.
- The list is computed in $O(n \log n)$. The last test has 100,000 plans.
- `0 <= low <= high`. If two plans have the same largest regret, take the one that comes first in `plans`.
- Results may differ from those of the tests by rounding.

### Hints

<details>
<summary>Hint 1: in which order do the plans appear?</summary>

Draw the costs as straight lines. From left to right, the cheapest line changes from time to time. What is true each time for the price per unit of the old one and the new one?

</details>

<details>
<summary>Hint 2: a list from which one also takes away</summary>

Go through the plans from the largest price per unit to the smallest and keep a list of the winners so far. The new plan wins from some point on. If the last one in the list only starts at this point or after it, it never wins and goes out. Then compare with the next one.

</details>

<details>
<summary>Hint 3: the largest regret</summary>

The regret of one plan is a line minus the lowest of many lines. What does the lowest of many lines look like, and where can the difference be the largest?

</details>

## Theory

### Where two plans cost the same

Let the plans $a$ and $b$ have the prices per unit $p_a > p_b$. They cost the same at

$$
x = \frac{F_b - F_a}{p_a - p_b}
$$

where $F$ are the fixed prices. Before it $a$ is cheaper, and after it $b$. This is the *break-even point*. For a very large load, only the price per unit counts. So the plans in the list have smaller and smaller prices per unit, and larger and larger fixed ones.

### Why two loads are enough for the regret

The cost of the cheapest plan is the minimum of straight lines. It bends only downward, so it is *concave*. A straight line minus something concave is *convex*: it bends only upward. A convex function on an interval has its maximum at one of the two ends. So the largest regret of a plan is its regret at `low` or at `high`, and nothing in between needs to be looked at.

## Explanation

The example shows something that feels wrong at first. A plan that is never the cheapest can be the most sensible choice. It is a little too expensive everywhere and never much too expensive. Whoever chooses the winner of a guessed load bets on that guess. If you know the range, and not where in it you will be, the plan with the least regret is a bet against yourself.

In most cases, the first function already ends the discussion. If the next break-even point is ten times as far away as the load that you expect, you need no better estimate. If it lies in the middle of your range, it pays to find out more about the load before you talk any longer about the plans.

Real prices are not straight lines. They have steps, since half a machine cannot be bought, and discounts for large amounts. And they leave out what costs the most in many companies: the hours of the people who look after it. Put these hours into the fixed price, and the point at which an own cluster pays moves far to the right.

A third number is missing here, and it is often the one that decides: what it costs to change the plan later. If it is cheap, choose for today.

The list of winners is the *lower envelope* of the lines. The same method gives the convex hull of points, and it speeds up some algorithms with a minimum over many lines.

## Afterwards

<details>
<summary>What is a break-even point?</summary>

The load at which two offers cost the same. Below it, the one with the smaller fixed price is cheaper, above it the one with the smaller price per unit.

</details>

<details>
<summary>What does it mean to choose the plan with the least regret?</summary>

For each plan, one looks at the worst case: how much more could it cost than the best one for the same load? One takes the plan for which this is smallest.

</details>

<details>
<summary>Why does one have to look only at the ends of the range of loads?</summary>

The regret is a straight line minus the minimum of straight lines, and this is convex. The maximum of a convex function lies at an end.

</details>
