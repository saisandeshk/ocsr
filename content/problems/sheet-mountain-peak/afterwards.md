<details>
<summary>The list is not sorted. What does binary search use here?</summary>

The question "does it still go up here?", `nums[i] < nums[i + 1]`, is yes before the peak and no from the peak on. You look for the first no.

</details>

<details>
<summary>Why is `nums[mid + 1]` never out of range?</summary>

While `lo < hi`, the middle is below `hi`, because the division rounds down. So `mid + 1` is at most `hi`.

</details>
