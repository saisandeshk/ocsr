<details>
<summary>Which smaller number already has almost the answer for `i`?</summary>

`i >> 1`, which has the same bits without the last one: `bits[i] = bits[i >> 1] + (i & 1)`. Or `i & (i - 1)`, which has exactly one 1 less.

</details>

<details>
<summary>What makes this dynamic programming?</summary>

Each answer is made from an earlier one in one step, and the order guarantees that the earlier one is there.

</details>
