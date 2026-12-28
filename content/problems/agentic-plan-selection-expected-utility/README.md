---
name: agentic-plan-selection-expected-utility
title: The cheap try that often fails, or the sure one? (expected cost)
tags: [agents, planning, probability]
difficulty: Intermediate
---

## Statement

There are several ways to get an answer. Ask a small model: that costs little, and works in 6 of 10 cases. Search the web: more expensive, and works more often. Ask a person: that costs a lot, and always works. One tries one after the other until one of them works. In which order?

An option is a tuple `(name, cost, chance)`. The cost is paid with each try, whether it works or not. Whether one works has nothing to do with the others.

Write three functions.

- `expected_cost(order)` returns the mean cost of trying the options of a list in this order, until one works or none is left.
- `best_order(options)` returns the same options in the order with the smallest expected cost.
- `chance_of_success(options)` returns the probability that at least one of them works.

### Example

The small model is the cheapest, and the person is the surest. Neither of the two decides alone.

```python
options = [("person", 50.0, 1.0), ("small model", 1.0, 0.6),
           ("web search", 3.0, 0.9), ("old notes", 2.0, 0.2)]
order = best_order(options)
print([name for name, *_ in order], round(expected_cost(order), 2))
print(round(expected_cost(options), 2))
by_cost = sorted(options, key=lambda o: o[1])
by_chance = sorted(options, key=lambda o: -o[2])
print(round(expected_cost(by_cost), 2), round(expected_cost(by_chance), 2))
print(chance_of_success(options[1:]))
```

```text output
['small model', 'web search', 'old notes', 'person'] 3.88
50.0
4.36 50.0
0.968
```

### Rules

- Costs are above 0, and chances lie from 0 to 1. An option with the chance 0 comes last, since it brings nothing.
- If two orders are equally good, options that are equally good stay in the order in which they came.
- An empty list costs 0 and has the chance 0.
- With 12 options there are 479 million orders. Do not try them all.

### Hints

<details>
<summary>Hint 1: when is an option paid for?</summary>

Only if all before it have failed. How likely is that?

</details>

<details>
<summary>Hint 2: exchange two neighbors</summary>

Take two options that follow each other, with the costs $c_1, c_2$ and the chances $p_1, p_2$. What do they cost together in one order, and what in the other? The rest of the list does not notice the exchange. When is the first order the cheaper one?

</details>

## Theory

### The order follows from two neighbors

The first order of two neighbors costs $c_1 + (1 - p_1)\,c_2$, and the other one $c_2 + (1 - p_2)\,c_1$. The first one is the cheaper one exactly if

$$p_1 c_2 > p_2 c_1 \quad \Longleftrightarrow \quad \frac{c_1}{p_1} < \frac{c_2}{p_2}$$

What comes after the two is reached with the same chance, $(1 - p_1)(1 - p_2)$, in both orders. So if any two neighbors stand the wrong way around, exchanging them helps, and the best order is the one sorted by $c / p$. This number has a meaning: it is the mean cost for one success, if one tried this option alone again and again.

## Explanation

The person costs 50 for a sure success, the search 3.33 for each one, the small model 1.67. The old notes are cheap, but at 2 for a chance of 0.2 they cost 10 per success, and come after the search.

The same rule answers other questions: in which order to run tests, so that the one that fails comes early for little time, and which filter of a query a database should apply first.

It holds only if the tries have nothing to do with each other. If the small model fails since the question is unclear, the large one mostly fails too. Then the second try is worth less than its chance says. And if speed matters, one can ask two at once, and pay for both.

## Afterwards

<details>
<summary>Several ways can be tried until one works. In which order is it cheapest on average?</summary>

By cost divided by chance of success, the smallest first. That is what each one costs per success.

</details>

<details>
<summary>What does this rule take for granted?</summary>

That the tries have nothing to do with each other. If one fails and that makes the next one less likely to work, the numbers no longer hold.

</details>
