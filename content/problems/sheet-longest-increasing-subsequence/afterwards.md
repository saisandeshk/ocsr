<details>
<summary>What is `tails[i]`, and why is the list always sorted?</summary>

The smallest value with which an increasing subsequence of length `i + 1` can end. A longer one contains a shorter one with a smaller end, so the values rise.

</details>

<details>
<summary>Is `tails` the subsequence itself?</summary>

No, only its length is right. For `[2, 5, 1]` it ends as `[1, 5]`, although the 1 comes after the 5.

</details>

<details>
<summary>What changes when equal values may follow each other?</summary>

`bisect_right` takes the place of `bisect_left`, so that an equal value makes the sequence longer instead of replacing one.

</details>
