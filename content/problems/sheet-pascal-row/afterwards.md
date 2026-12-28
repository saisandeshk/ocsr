<details>
<summary>You keep only one row of Pascal's triangle and update it in place. In which direction?</summary>

From right to left, because each value needs the old value to its left. From left to right `[1, 1]` becomes `1 2 2` instead of `1 2 1`. The knapsack with one row has the same rule.

</details>

<details>
<summary>The next value of the row is `value * (row - i) // (i + 1)`. Why do you multiply before you divide?</summary>

The product can always be divided without a remainder, the value alone cannot. In row 3, `3 // 2 * 2` gives 2 instead of 3.

</details>
