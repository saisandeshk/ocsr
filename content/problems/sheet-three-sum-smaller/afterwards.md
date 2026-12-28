<details>
<summary>You count triples with a sum below a target. Why does one hit count `hi - lo` triples at once?</summary>

If the value at `hi` is small enough, so is every one between `lo` and `hi`. They all go with the same first two values, and then `lo` can move on.

</details>

<details>
<summary>The task speaks of positions `i < j < k`. Why may you sort the list nevertheless?</summary>

The sum does not depend on the order, so each set of three positions counts once, whatever order they come in. If the task asked for `nums[i] < nums[j] < nums[k]` at rising positions, sorting would destroy it.

</details>

<details>
<summary>How do you count the triples whose sum lies between two bounds?</summary>

Count those below the upper bound and take away those below the lower one. A count of "less than" is often easier to get than a count of "between".

</details>
