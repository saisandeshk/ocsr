<details>
<summary>Each value may stay at most twice in a sorted list. What do you compare a new value with?</summary>

With the value two places before the writing position. If they are equal, two copies are there already. For at most `k` copies it is the value `k` places back.

</details>

<details>
<summary>Why with `a[write - 2]` and not with `a[read - 2]`, when the list is changed in place?</summary>

The places behind the reading position may have been written over. `[1, 1, 1, 2, 2, 3]` then loses a 2, because the first 2 was moved to the place that is looked at. Compare with what was kept, not with what was read.

</details>
