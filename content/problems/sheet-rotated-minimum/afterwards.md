<details>
<summary>Why compare the middle with `nums[hi]` and not with `nums[lo]`?</summary>

A middle value above the last one means that the minimum is to its right, and otherwise it is at `mid` or to its left. Compared with `nums[lo]`, a list that was never rotated looks as if the minimum were on the right.

</details>

<details>
<summary>Why `hi = mid`, but `lo = mid + 1`?</summary>

When the middle is not above the last value, it may be the minimum itself, so it stays in. When it is above, it cannot be, so it goes.

</details>
