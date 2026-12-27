<details>
<summary>In the version with `low`, `mid` and `high` that reads the list once: why does `mid` not move after a swap with `high`?</summary>

The value that came from the right has not been looked at yet. After a swap with `low` it may move on, because everything before `mid` has been looked at.

</details>

<details>
<summary>Counting the three values gives the same list. When is counting not enough?</summary>

When the values are more than their color. Records that are sorted by a color have to be moved themselves, and then you need the swaps.

</details>
