<details>
<summary>Nodes are grouped by columns, from top to bottom, and by value where two share a place. What do you store for each node?</summary>

Its column, its row and its value, so that an ordinary sort by `(row, value)` puts each column in order. Whatever a task says about order belongs into the key.

</details>

<details>
<summary>You walk level by level, so the rows come in order anyway. Why is there still a sort within the columns?</summary>

Two nodes can have the same row and the same column. In `[1, 2, 3, 4, 6, 5, 7]` the walk meets the 6 before the 5, and the smaller one has to come first.

</details>
