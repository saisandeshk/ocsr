<details>
<summary>You know at which index the smallest value of a rotated sorted list stands. How do you run an ordinary binary search on that list?</summary>

Search positions `0..n-1` as if it were sorted, and read `nums[(i + count) % n]` for position `i`. No case for the two halves is needed.

</details>

<details>
<summary>Why can the number of rotations not be told from a list such as `[1, 1, 1]`?</summary>

Every rotation of it looks the same. The task has one answer only because all values are different, so read the rules for repeated values before you trust the search.

</details>
