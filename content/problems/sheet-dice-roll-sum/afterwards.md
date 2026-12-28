<details>
<summary>You count the ways to reach a sum with several dice. What does `row[t]` hold after `d` rounds, and from what does it follow?</summary>

The number of ways to get `t` with `d` dice. The last die shows 1 to `faces`, so it is the sum of the entries at `t - faces` to `t - 1` in the row before.

</details>

<details>
<summary>Each entry is a sum over a stretch of the last row. How do you avoid a loop over the faces?</summary>

With prefix sums of that row: the sum is the difference of two of them. Whenever an entry needs a sum over neighbors, prefix sums save one loop.

</details>

<details>
<summary>Why does `2 + 5` count as something else than `5 + 2` here, and not when you pay with coins?</summary>

The dice are different, first and second. The loop over the dice is outside and each die is used exactly once, so the order is part of the result. For coins without an order the loop runs over the kinds of coins.

</details>
