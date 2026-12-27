<details>
<summary>How do you know in one step that a diagonal is taken?</summary>

`row - col` is the same for all cells of a diagonal in one direction, and `row + col` for all in the other. Two sets of such numbers are enough.

</details>

<details>
<summary>The search places one queen per row. What does that rule out from the start?</summary>

Two queens in a row. For `n = 8` there are 4,426,165,368 ways to choose 8 of 64 cells, but only $8^8$, about 17 million, with one in each row, and most of those are cut after a few queens.

</details>
