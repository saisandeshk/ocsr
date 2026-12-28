<details>
<summary>A sorted list holds different positive numbers. How many numbers are missing before `nums[i]`?</summary>

`nums[i] - (i + 1)`: without gaps the value at index `i` would be `i + 1`. This count never falls from left to right, so you can search in it.

</details>

<details>
<summary>You found that `lo` values of the list lie before the `k`-th missing number. Why is the answer `lo + k`?</summary>

Up to the answer there are exactly `k` missing numbers and `lo` present ones, and together they are `1, 2, 3, ...` without a gap. It also holds when the answer lies behind the whole list.

</details>
