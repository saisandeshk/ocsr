---
name: decision-flip
title: How certain is this decision? (weighted scores, and when they flip)
tags: [architecture, decision-making]
difficulty: Beginner
---

## Statement

Three ways to build something, four criteria, points from 1 to 5, and a weight for each criterion. One multiplies, adds up, and the first option wins with 64 to 63. Decided? The weights are a feeling. Whether "cheap" counts three or four times is not something anybody has measured. If the winner changes as soon as a weight is moved a little, the table has not decided anything. If it stays the same when the weight is doubled, one can stop arguing about it.

So the interesting number is not the sum, but how far each weight can be moved. Write three functions. `scores` is a dictionary from an option to a dictionary from the criterion to its points, `weights` is a dictionary from the criterion to its weight.

- `winner(scores, weights)` returns the option with the largest weighted sum.
- `safe_range(scores, weights, criterion)` returns the pair `(low, high)`: between these limits, the weight of this criterion can be changed, and the winner still has a sum that nobody exceeds. All other weights stay as they are.
- `closest_flip(scores, weights)` returns the pair `(criterion, limit)` that is reached by the smallest *relative* change. If a weight $w$ has the limit $g$, the relative change is $|g - w| / w$. If no change of a single weight makes the winner lose, return `None`.

### Example

```python
scores = {
    "own machines": {"price": 5, "effort": 1, "freedom": 5, "speed": 4},
    "rented machines": {"price": 3, "effort": 3, "freedom": 4, "speed": 4},
    "finished service": {"price": 2, "effort": 5, "freedom": 1, "speed": 4},
}
weights = {"price": 4, "effort": 5, "freedom": 3, "speed": 6}
print(winner(scores, weights))
for criterion in weights:
    low, high = safe_range(scores, weights, criterion)
    print(f"{criterion:8} {weights[criterion]}: {low:.2f} to {high:.2f}")
print(closest_flip(scores, weights))
```

```text output
own machines
price    4: 3.50 to inf
effort   5: 0.00 to 5.50
freedom  3: 2.00 to inf
speed    6: 0.00 to inf
('effort', 5.5)
```

It is enough to count the effort 5.6 times in place of 5 times, and the rented machines win. The speed has the largest weight and no influence at all, because all options have the same points there.

### Rules

- There are at least two options. All of them have points for all criteria. Weights are positive.
- If several options have the same sum, the one that comes first in `scores` is the winner.
- `low` is at least 0. If the winner still wins without the criterion, it is `0.0`. `high` is `math.inf` if the weight can become as large as one likes.
- A limit of `0.0` is no flip for `closest_flip`, since a weight cannot go below it. If two changes are equally large, take the criterion that comes first in `weights`, and the lower limit before the upper one.

### Hints

<details>
<summary>Hint 1: compare with one opponent at a time</summary>

The lead of the winner over a certain opponent is a sum over all criteria. How does it change if you move a single weight? It is a straight line.

</details>

<details>
<summary>Hint 2: which side is limited?</summary>

If the winner is better than the opponent in this criterion, a larger weight only helps them, and the opponent sets a limit at the bottom. If the winner is worse, the limit is at the top. The narrowest limits of all opponents count.

</details>

## Explanation

Such tables have a bad reputation, since everybody has seen how the weights were adjusted until the desired result came out. The range turns this around. It shows on which question the decision hangs. In the example, this is not the question about the speed, though it has the largest weight and will be discussed the longest. It is: how much is the additional effort worth to us in money? One can talk about this, and one can find out more about it.

There are three outcomes. If the ranges are wide, the decision is robust, and further discussion of the weights is a waste. If one range is narrow, it is worth finding out exactly this. If all are narrow, the options are nearly equally good. Then take the one that is the most convenient to change again later.

There is one more thing that can be seen without any weights. If an option is at least as bad as another one in every criterion, and worse in one, then it never wins, whatever the weights are. One can cross it out and has one discussion less.

The method has limits. Points from 1 to 5 suggest that the step from 1 to 2 is as large as the one from 4 to 5. A bad mark in one criterion can be balanced by good ones elsewhere. If something is a condition, "the data must stay in the country", it is not a criterion with a weight, but a filter before the table. And here one weight is moved at a time. If two change together, the winner may flip much sooner.

Whoever writes down an architecture decision should write down these limits too. In two years, somebody will ask if it is still right. "Effort counted five times, and above 5.5 we would have rented machines" is an answer that one can check.

## Afterwards

<details>
<summary>Why is the difference between the sums of two options not enough to judge how certain a decision is?</summary>

The weights are estimates. What counts is by how much a weight has to change until something else wins.

</details>

<details>
<summary>When does a criterion have no influence on a decision, however large its weight is?</summary>

If all options have the same points in it.

</details>

<details>
<summary>When can an option be crossed out without talking about weights?</summary>

If another one is at least as good in every criterion and better in one. Then it cannot win with any weights.

</details>
