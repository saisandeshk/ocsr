<details>
<summary>You count pairs with `nums[i] > 2 * nums[j]` during merge sort. Why not within the merge itself?</summary>

The merge compares with `nums[j]`, the count with `2 * nums[j]`, and the two want to move at different times. In `[2, 3, 1, 1]` such a count finds none of the two pairs. Count in a pass of its own before merging.

</details>

<details>
<summary>While counting across two sorted halves, why does the right pointer never go back?</summary>

The next value on the left is at least as large, so everything that was small enough before still is. The two pointers together make one pass.

</details>

<details>
<summary>Can two equal values be a reverse pair, `x > 2 * x`?</summary>

Yes, when they are negative: -5 is larger than -10. For `[-5, -5]` the answer is 1. Rules that contain a factor are worth a test with negative numbers.

</details>
