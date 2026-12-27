<details>
<summary>Cut a rotated sorted list anywhere. What is true for at least one of the two parts?</summary>

It is sorted. For a sorted part its two ends say whether the target can be in it, and that is all a round needs.

</details>

<details>
<summary>Why does the test say `nums[lo] <= nums[mid]`, with the `=`?</summary>

With two values left, `mid` is `lo`, and a part of one value is sorted. Without the `=` the search goes the wrong way: in `[3, 1]` it does not find the 1.

</details>

<details>
<summary>What changes when values may repeat?</summary>

When `nums[lo]`, `nums[mid]` and `nums[hi]` are equal you cannot tell the sides apart: `[1, 0, 1, 1, 1]` and `[1, 1, 1, 0, 1]` look the same. You can drop one value at each end, and the worst case becomes `n` steps.

</details>
