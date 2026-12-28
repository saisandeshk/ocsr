<details>
<summary>For every key you store values with their times and ask for the latest one up to `t`. Why does no sort appear in the solution?</summary>

The times only increase, so each list is in order by itself. If late entries could come, putting one in would move all behind it, and you would think about a tree.

</details>

<details>
<summary>How do you find the entry, and what is the edge case?</summary>

The first time after `t`, found by binary search, less one place. If that is before the start of the list, there was nothing yet, and an index of -1 would give the last value in Python.

</details>
