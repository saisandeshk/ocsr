<details>
<summary>What holds for `lo` and `hi` at the start of each round, and why do they become `mid + 1` and `mid - 1`?</summary>

If the target is in the list, it lies in `nums[lo..hi]`, both ends included. `mid` has been compared, so it can go. With `hi = mid` the range may stay as it is, and the loop never ends.

</details>

<details>
<summary>How many values does it read at most in a list of a million?</summary>

20, because each round halves what is left, and $2^{20}$ is above a million.

</details>
