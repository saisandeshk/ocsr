<details>
<summary>How many paths are there, without a table?</summary>

Every path has `rows - 1` steps down and `cols - 1` steps to the right, in any order. So it is the number of ways to choose which steps go down: $\binom{rows + cols - 2}{rows - 1}$.

</details>

<details>
<summary>When does the formula stop helping, and the table goes on working?</summary>

As soon as the cells differ, with blocked ones or with costs. The table needs only the row above the present one.

</details>
