<details>
<summary>While you merge two sorted halves, the value on the right is the smaller one. How many inversions does that add, and why all at once?</summary>

As many as there are values left in the left half: `len(left) - i`. If the first of them is larger, the rest are too, because the half is sorted, and all of them stand before the right value in the list.

</details>

<details>
<summary>Equal values are no inversion. Which part of the merge takes care of that?</summary>

The `=` in `left[i] <= right[j]`. With `<`, an equal value from the right would be placed first and be counted with the ones on the left.

</details>

<details>
<summary>Which other tasks can be solved by counting while merging?</summary>

Those that count pairs `i < j` with a condition on the two values, such as `nums[i] > 2 * nums[j]`. Split in the middle, let recursion count within the halves, and count the pairs across while both halves are sorted.

</details>
