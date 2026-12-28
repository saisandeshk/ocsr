---
name: production-ml-online-vs-batch-inference
title: Tonight for everybody, or when somebody asks? (batch and online)
tags: [mlops, serving]
difficulty: Intermediate
---

## Statement

A shop wants to show each customer ten things that they might like. The model can work through all customers at night, hundreds at a time, so that one result costs little. But most of them do not come tomorrow, and their results are thrown away. Or it calculates when somebody comes. Then nothing is wasted, but one result at a time is expensive, and the customer waits for it.

`chances[i]` is the probability that customer `i` comes tomorrow. A result costs `night` if it is calculated at night, and `live` if it is calculated when the customer comes. At night there is time for at most `room` results.

Write `plan(chances, night, live, room)`. It returns a pair: the customers to be calculated tonight, as a sorted list of their numbers, and the expected cost for all customers. The customers are chosen so that this cost is as small as possible.

### Example

```python
chances = [0.9, 0.02, 0.5, 0.1, 0.04, 0.7]
for room in (0, 2, 6):
    who, cost = plan(chances, night=0.1, live=1.0, room=room)
    print(room, who, round(cost, 2))
print("all at night:", round(len(chances) * 0.1, 2))
```

```text output
0 [] 2.26
2 [0, 5] 0.86
6 [0, 2, 5] 0.46
all at night: 0.6
```

### Rules

- A customer is calculated at night only if that is cheaper on average. If both cost the same, it is done live.
- If there is not room for all who would be worth it, take those with whom most is saved. Of customers with equal chances, those with smaller numbers come first.
- The tests allow for rounding in the cost.

### Hints

<details>
<summary>Hint 1: one customer</summary>

A result from the night costs `night` in any case. A live one costs `live` with the probability `chances[i]`, and nothing otherwise. What is that on average?

</details>

<details>
<summary>Hint 2: the order</summary>

Whoever comes with the higher probability saves more. So sort by chance, and `sorted` keeps the order of equal ones.

</details>

## Theory

### The line between the two

A customer belongs to the night if

$$\text{night} < \text{chance} \cdot \text{live}, \quad \text{so if} \quad \text{chance} > \frac{\text{night}}{\text{live}}$$

If a result at night costs a tenth, everybody who comes with more than 10 percent is worth it. Neither "all at night" nor "all live" is best, as the example shows, but a mixture of the two.

### Few customers, most visits

In most shops, a small part of the customers makes most of the visits. So the night can be short. If one calculates in advance for the most frequent tenth, perhaps half of all visits are served at once, and the machines for the day have half as much to do.

## Explanation

Cost is one side. The other two are age and waiting. A result from the night does not know that the customer has bought a tent this morning, and goes on showing tents. On the other hand, it is there at once, and it does not break down when at eight in the evening everybody comes at the same time.

Many systems therefore divide the work in another way. At night, a large model chooses 500 things out of a million for each customer. In the moment of the visit, a small one sorts these 500 by what has happened today.

There are always customers without a result from the night: new ones, and those who were not expected. The program needs an answer for them, too, and be it the list of what is bought most.

## Afterwards

<details>
<summary>When is it worth calculating a result in advance?</summary>

If the chance that it is needed is larger than the cost in advance divided by the cost at the moment.

</details>

<details>
<summary>What speaks against calculating everything at night, apart from the cost?</summary>

The results do not know what has happened since, and there is none for new customers.

</details>
