<details>
<summary>You keep one row of the table. What stands in `row[c]` and in `row[c - 1]` at the moment when you compute cell `c`?</summary>

In `row[c]` still the value of the cell above, in `row[c - 1]` already the new one of the left neighbor. Exactly these two are needed.

</details>

<details>
<summary>You may now move in all four directions. Why does the table no longer work?</summary>

There is no order in which every cell comes after all cells it depends on. With costs of 0 or more it is a shortest path, and Dijkstra's method finds the order while it runs.

</details>
