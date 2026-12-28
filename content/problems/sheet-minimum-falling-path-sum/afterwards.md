<details>
<summary>A path may begin and end in any column. Where do these two freedoms appear in the solution?</summary>

The first row begins with its own values, all of them allowed. The answer is the smallest value of the last row.

</details>

<details>
<summary>Each cell reads three cells of the row above. Why is one list, overwritten in place, not enough here?</summary>

Cell `c + 1` still needs the old value of cell `c`, and that would be gone by then. Keep the old row, or one saved value.

</details>
