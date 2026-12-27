<details>
<summary>`hi` starts at `len(nums)`, not at the last index. Why?</summary>

`len(nums)` is a possible answer, when every value is smaller. The answer always lies in `lo..hi`, and the loop ends when the two meet.

</details>

<details>
<summary>How do you get the first value above the target from this loop, and how the last value that is not above it?</summary>

Compare with `<=` instead of `<`: that finds the first one above. The last one that is not above stands right before it.

</details>

<details>
<summary>What does binary search need, if not a sorted list?</summary>

A question whose answer is no up to some point and yes from there on. It finds the first yes. A sorted list is one case, the smallest speed that is fast enough is another.

</details>
