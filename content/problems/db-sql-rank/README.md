---
name: db-sql-rank
title: Two golds and no silver
tags: [sql, window-functions]
difficulty: Intermediate
---

## Statement

Two runners reach the finish in the same time, faster than all others. Both get a gold medal. Then there is no silver, and the next one gets bronze: two people were faster, so this is the third place. In sport, your place is the number of those who were better, plus one.

Write a query that lists the medals of each event, so all results with the place 1, 2 or 3: `event`, `place`, `athlete` and `seconds`.

### Example

```text output
+-------+-------+---------+---------+
| event | place | athlete | seconds |
+-------+-------+---------+---------+
| 100 m |     1 | Adu     |    10.1 |
| 100 m |     1 | Bek     |    10.1 |
| 100 m |     3 | Cho     |    10.3 |
| 200 m |     1 | Adu     |    20.5 |
| 200 m |     2 | Eze     |    20.9 |
| 200 m |     2 | Fry     |    20.9 |
| 200 m |     2 | Gil     |    20.9 |
+-------+-------+---------+---------+
```

In the 200 m, three runners share the second place. The next one, with 21.0, is fifth.

### Rules

- The shortest time is the best one.
- Runners with the same time have the same place, and all of them get the medal.
- The rows are sorted by `event`, then by `place`, then by `athlete`.

### Hints

<details>
<summary>Hint 1: which of the three?</summary>

`ROW_NUMBER`, `RANK` and `DENSE_RANK` differ only where two values are equal. Which of them leaves a gap after a tie? The table in [the problem with the parcels](db-sql-row-number) shows all three.

</details>

<details>
<summary>Hint 2: a condition on the place</summary>

`WHERE` comes before the places are computed. So compute them in an inner query, and ask for the first three in the outer one.

</details>

## Theory

### Counting the better ones

For a runner $i$ in an event:

$$\text{rank}_i = 1 + \#\{\,j : t_j < t_i\,\}$$

Two runners with the same time have the same runners in front of them, so they get the same place. Whoever comes after a tie has the tied ones all in front, so places are skipped. `RANK` is this formula.

With it, the number of medals is not fixed. In the example, the 200 m has four. If fairness counts, this is right. If the podium has room for exactly three, `ROW_NUMBER` cuts there, and one has to say by which rule a tie is broken.

## Explanation

`PARTITION BY event` lets the places begin anew in every event. `ORDER BY seconds` puts the shortest time first. For points instead of times it would be `DESC`, and mixing this up gives the medals to the slowest.

`ROW_NUMBER() … <= 3` would give the 200 m three medals, and one of the runners with 20.9 would go home without one, by the luck of the order in the table. `DENSE_RANK() … <= 3` would give bronze to the third best *time*, and Diaz would get a medal with three people in front.

The word `RANK` inside `OVER` is ordered by the window. The order of the finished result is a different matter and needs an `ORDER BY` of its own.

## Afterwards

<details>
<summary>Which places does RANK give for the times 10, 10, 12 and 13?</summary>

1, 1, 3 and 4. The place is the number of better ones, plus one.

</details>

<details>
<summary>Why is a second query needed to keep only the first three places?</summary>

`WHERE` is worked out before the window functions. In an outer query, the place is an ordinary column.

</details>
